<?php
// Local clients and server share only the disposable container's loopback interface.
const ORIGIN = 'http://127.0.0.1:9080';
const ACCOUNTS = ['river', 'garden', 'tutor', 'guest', 'sibling'];

function requireResult(bool $ok, string $check): void {
    if (!$ok) {
        throw new RuntimeException($check);
    }
}

requireResult(PHP_SAPI === 'cli' && file_exists('/run/.containerenv'), 'Expected disposable container');
requireResult(getenv('NEXTCLOUD_CONFIG_DIR') === '/tmp/config' && is_file('/tmp/config/lab.config.php'),
    'Expected temporary lab configuration');

function run(array $command): string {
    $process = proc_open($command, [1 => ['pipe', 'w']], $pipes);
    $result = stream_get_contents($pipes[1]);
    fclose($pipes[1]);
    requireResult(proc_close($process) === 0, 'Lab command failed');
    return trim($result);
}

function startServer() {
    $server = proc_open(['php', '-d', 'session.save_path=/tmp/sessions', '-S', '127.0.0.1:9080'],
        [1 => ['file', '/dev/null', 'w'], 2 => ['file', '/dev/null', 'w']], $pipes);
    for ($i = 0; $i < 50; ++$i) {
        $ready = @fsockopen('127.0.0.1', 9080);
        if ($ready) {
            fclose($ready);
            return $server;
        }
        usleep(100000);
    }
    throw new RuntimeException('Lab server failed to start');
}

function stopServer($server): void {
    proc_terminate($server);
    proc_close($server);
}

final class Client {
    private CurlHandle $request;
    private string $token = '';

    public function __construct(private string $account) {
        $this->request = curl_init();
        curl_setopt_array($this->request, [
            CURLOPT_TIMEOUT => 15, CURLOPT_COOKIEFILE => '', CURLOPT_RETURNTRANSFER => true,
            CURLOPT_FOLLOWLOCATION => true, CURLOPT_MAXREDIRS => 3,
        ]);
    }

    private function send(string $path, ?array $form = null): array {
        $headers = ['Origin: ' . ORIGIN];
        if ($this->token !== '') {
            $headers[] = 'requesttoken: ' . $this->token;
            $headers[] = 'OCS-APIRequest: true';
        }
        curl_setopt($this->request, CURLOPT_URL, ORIGIN . $path);
        curl_setopt($this->request, CURLOPT_HTTPHEADER, $headers);
        if ($form !== null) {
            curl_setopt($this->request, CURLOPT_POSTFIELDS, http_build_query($form));
        } else {
            curl_setopt($this->request, CURLOPT_HTTPGET, true);
        }
        $body = curl_exec($this->request);
        requireResult(is_string($body), 'Local HTTP request failed');
        return [curl_getinfo($this->request, CURLINFO_RESPONSE_CODE), $body];
    }

    public function login(): void {
        [$status, $page] = $this->send('/index.php/login');
        requireResult($status === 200 && preg_match('/data-requesttoken="([^"]+)"/', $page, $m), 'Login page');
        [$status, $page] = $this->send('/index.php/login', [
            'user' => $this->account, 'password' => file_get_contents('/tmp/' . $this->account . '.txt'),
            'requesttoken' => $m[1],
        ]);
        requireResult($status === 200 && preg_match('/data-requesttoken="([^"]+)"/', $page, $m), 'Login response');
        $this->token = $m[1];
    }

    public function logout(): void {
        $this->send('/index.php/logout?requesttoken=' . rawurlencode($this->token));
        $this->signedOut();
    }

    public function signedOut(): void {
        [$code] = $this->send('/ocs/v2.php/cloud/user?format=json');
        requireResult($code === 401, 'Session still active for ' . $this->account . ' (' . $code . ')');
        [$fileStatus] = $this->send('/remote.php/dav/files/' . $this->account . '/bridge.csv');
        requireResult($fileStatus === 401, 'File session still active');
    }

    public function check(bool $shared): void {
        [$status, $body] = $this->send('/ocs/v2.php/cloud/user?format=json');
        requireResult($status === 200 && json_decode($body, true)['ocs']['data']['id'] === $this->account,
            'Wrong signed-in identity');
        $folder = '/remote.php/dav/files/' . $this->account . '/';
        [$status, $body] = $this->send($folder . 'bridge.csv');
        requireResult($shared ? $status === 200 && $body === "Trial,Pencils\nFlat,2\nFolded,6\n" : $status === 404,
            'Wrong file visibility for ' . $this->account . ' (' . $status . ')');
        [$status, $body] = $this->send($folder . 'private.txt');
        requireResult($this->account === 'river' ? $status === 200 && $body === 'Fictional observation' : $status === 404,
            'Private observation visibility');
        [$status, $body] = $this->send($folder . 'garden.txt');
        $other = in_array($this->account, ['river', 'garden'], true);
        requireResult($other ? $status === 200 && $body === 'Updated by Garden' : $status === 404,
            'Separate file scope or edit changed');
    }
}

function invalidate(string $account, int $minimum = 0): void {
    $list = ['php', 'occ', 'user:auth-tokens:list', $account, '--output=json'];
    $sessions = json_decode(run($list), true, flags: JSON_THROW_ON_ERROR);
    requireResult(count($sessions) >= $minimum, 'Expected independent sessions');
    foreach ($sessions as $session) {
        run(['php', 'occ', 'user:auth-tokens:delete', $account, (string)$session['id']]);
    }
    requireResult(json_decode(run($list), true) === [], 'Old session record remains');
}

function checkFiles(string $stage): void {
    requireResult(run(['php', '/tmp/check.php', $stage]) === 'verified ' . $stage, 'Files check: ' . $stage);
}

function checkClosed(): void {
    requireResult(@fsockopen('127.0.0.1', 9080) === false, 'Listener open during isolated restore');
}

// This gate models the test operator's decision outside the snapshot. No real grants or UI.
function resumeReviewedCopy(string $restore, ?array $approval) {
    checkClosed();
    if ($approval !== ['restore' => $restore, 'owner' => 'river', 'file' => 'bridge.csv',
            'recipient' => 'garden', 'permission' => 'read']) {
        return null;
    }
    checkFiles('pending');
    checkFiles('approve-garden');
    checkFiles('after');
    return startServer();
}

// Each client has its own in-memory cookie jar. Only the server state goes in the snapshot.
requireResult(mkdir('/tmp/sessions', 0700), 'Expected fresh session directory');
$server = startServer();
foreach (ACCOUNTS as $id) {
    $clients[$id] = new Client($id);
    $clients[$id]->login();
    $clients[$id]->check(in_array($id, ['river', 'garden', 'tutor'], true));
}
$secondTutor = new Client('tutor');
$secondTutor->login();
$secondTutor->check(true);
// Leave one signed-in client untouched until after restore.
$awayTutor = new Client('tutor');
$awayTutor->login();
$awayTutor->check(true);
$clients['guest']->logout();
echo "checked sign in and sign out\n";
stopServer($server);
run(['tar', '-czf', '/tmp/earlier.tar.gz', '-C', '/tmp', 'config', 'data']);
$server = startServer();
$clients['tutor']->check(true);
checkFiles('revoke');
$clients['tutor']->check(false);
$secondTutor->check(false);
$clients['garden']->check(true);
echo "checked file revocation in an active session\n";
invalidate('tutor', 3);
$clients['tutor']->signedOut();
$secondTutor->signedOut();
$clients['garden']->check(true);
echo "checked tutor session termination\n";
stopServer($server);
// Keep the old instance intact and block sign-in until the earlier copy has been reconciled.
foreach (['config', 'data', 'sessions'] as $directory) {
    requireResult(rename('/tmp/' . $directory, '/tmp/first-' . $directory), 'Isolate previous server');
}
requireResult(mkdir('/tmp/sessions', 0700), 'Expected fresh session directory');
run(['tar', '-xzf', '/tmp/earlier.tar.gz', '-C', '/tmp']);
checkClosed();
checkFiles('before');
checkFiles('quarantine');
checkFiles('pending');
foreach ([...ACCOUNTS, 'lab-owner'] as $id) {
    // Require evidence that the snapshot actually brought old sessions back.
    invalidate($id, match ($id) {
        'tutor' => 3,
        'river', 'garden', 'sibling' => 1,
        default => 0,
    });
}
echo "checked restored tokens and quarantined grants\n";

$restore = bin2hex(random_bytes(16));
$approval = ['restore' => $restore, 'owner' => 'river', 'file' => 'bridge.csv',
    'recipient' => 'garden', 'permission' => 'read'];
foreach ([null, ['restore' => 'earlier'] + $approval, ['recipient' => 'tutor'] + $approval,
          ['file' => 'private.txt'] + $approval, ['permission' => 'edit'] + $approval] as $invalid) {
    requireResult(resumeReviewedCopy($restore, $invalid) === null, 'Incorrect approval accepted');
    checkClosed();
}
echo "checked missing, stale and out-of-scope approvals stay offline\n";
$server = resumeReviewedCopy($restore, $approval);
$awayTutor->signedOut();
$secondTutor->signedOut();
foreach (ACCOUNTS as $id) {
    $clients[$id]->signedOut();
    $fresh = new Client($id);
    $fresh->login();
    $fresh->check(in_array($id, ['river', 'garden'], true));
}
stopServer($server);
echo "checked old sessions and new logins after restore\n";
