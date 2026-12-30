<?php
// Runs only in the disposable offline fixture created by workspace_nextcloud.py.
use OCA\Files_Versions\Versions\IVersionManager;
use OCP\Constants;
use OCP\Files\IRootFolder;
use OCP\IUserManager;
use OCP\Server;
use OCP\Share\IManager;
use OCP\Share\IShare;

function verify(bool $ok, string $message): void {
    if (!$ok) {
        throw new RuntimeException($message);
    }
}

function grantRead(IManager $shares, $file, string $owner, string $recipient): void {
    $share = $shares->newShare();
    $share->setNode($file);
    $share->setShareType(IShare::TYPE_USER);
    $share->setSharedBy($owner);
    $share->setSharedWith($recipient);
    $share->setPermissions(Constants::PERMISSION_READ);
    $shares->createShare($share);
}

verify(PHP_SAPI === 'cli' && file_exists('/run/.containerenv'), 'Run this fixture in the lab container');
verify(getenv('NEXTCLOUD_CONFIG_DIR') === '/tmp/config' && file_exists('/tmp/config/lab.config.php'),
    'Expected temporary lab configuration');
require '/usr/src/nextcloud/lib/base.php';
verify(Server::get(\OCP\IConfig::class)->getSystemValue('datadirectory') === '/tmp/data', 'Unexpected data path');
$users = Server::get(IUserManager::class);
$root = Server::get(IRootFolder::class);
$shares = Server::get(IManager::class);
$stage = $argv[1];
verify($users->userExists('lab-owner'), 'Missing lab account');
if ($stage === 'prepare') {
    foreach (['river', 'garden', 'tutor', 'guest', 'sibling'] as $id) {
        $password = bin2hex(random_bytes(24));
        if (getenv('LAMP_HTTP_LAB') === '1') {
            verify(file_put_contents('/tmp/' . $id . '.txt', $password) === strlen($password),
                'Missing temporary sign-in fixture');
        }
        verify((bool)$users->createUser($id, $password), 'Missing test identity');
    }
}
$garden = $root->getUserFolder('garden');
$river = $root->getUserFolder('river');
$owner = $users->get('river');
$versions = Server::get(IVersionManager::class);
$original = "Trial,Pencils\nFlat,2\n";
$current = $original . "Folded,6\n";
if ($stage === 'prepare') {
    $river->newFile('private.txt', 'Fictional observation');
    $file = $river->newFile('bridge.csv', $original);
    $versions->createVersion($owner, $file);
    $file->putContent($current);
    foreach (['garden', 'tutor'] as $recipient) {
        grantRead($shares, $file, 'river', $recipient);
        $users->get($recipient)->setDisplayName('Visiting adult');
    }
    // A separately owned file and grant outside the scope of the review.
    $other = $garden->newFile('garden.txt', 'First copy');
    grantRead($shares, $other, 'garden', 'river');
    $other->putContent('Updated by Garden');
    echo 'verified ' . $stage;
    exit(0);
}
$file = $river->get('bridge.csv');
if (in_array($stage, ['revoke', 'quarantine'], true)) {
    foreach ($stage === 'revoke' ? ['tutor'] : ['tutor', 'garden'] as $recipient) {
        $grants = $shares->getSharedWith($recipient, IShare::TYPE_USER);
        $matches = array_filter($grants, fn($grant) => $grant->getSharedBy() === 'river'
            && $grant->getNodeId() === $file->getId());
        verify(count($matches) === 1, 'Expected one matching grant');
        $shares->deleteShare(reset($matches));
    }
    echo 'verified ' . $stage;
    exit(0);
}
if ($stage === 'approve-garden') {
    verify(!$garden->nodeExists('bridge.csv') && !$root->getUserFolder('tutor')->nodeExists('bridge.csv'),
        'Existing access must be cleared before review');
    grantRead($shares, $file, 'river', 'garden');
    echo 'verified ' . $stage;
    exit(0);
}
verify(in_array($stage, ['before', 'pending', 'after'], true), 'Unknown check');
verify($users->get('garden')->getDisplayName() === 'Visiting adult'
    && $users->get('tutor')->getDisplayName() === 'Visiting adult', 'Expected matching display names');
$other = $river->get('garden.txt');
verify($other->getOwner()->getUID() === 'garden' && $other->getContent() === 'Updated by Garden'
    && !$other->isUpdateable() && !$other->isShareable(), 'Unrelated read permission or edit changed');
verify($river->get('private.txt')->getContent() === 'Fictional observation', 'Missing private note');
verify($file->getContent() === $current, 'Changed owner copy');
verify(!$shares->shareApiAllowLinks($owner), 'Public links enabled');
$link = $shares->newShare();
$link->setNode($file);
$link->setShareType(IShare::TYPE_LINK);
$link->setSharedBy('river');
$link->setPermissions(Constants::PERMISSION_READ);
try {
    $shares->createShare($link);
    throw new RuntimeException('Created a public link');
} catch (Exception $error) {
    verify($error->getMessage() === 'Link sharing is not allowed', 'Unexpected share result');
}
verify(!$shares->getSharesBy('river', IShare::TYPE_LINK), 'Unexpected public link');
$history = $versions->getVersionsForFile($owner, $file);
$foundOriginal = false;
foreach ($history as $version) {
    $stream = $versions->read($version);
    if (stream_get_contents($stream) === $original) {
        $foundOriginal = true;
    }
    fclose($stream);
}
verify($foundOriginal, 'Missing earlier attempt');
foreach (['garden', 'tutor', 'guest', 'sibling'] as $recipient) {
    $folder = $root->getUserFolder($recipient);
    $allowed = ($stage !== 'pending' && $recipient === 'garden') || ($stage === 'before' && $recipient === 'tutor');
    verify($folder->nodeExists('garden.txt') === ($recipient === 'garden'), 'Unrelated file visibility');
    $grants = $shares->getSharedWith($recipient, IShare::TYPE_USER);
    verify(count($grants) === (int)$allowed, 'Unexpected grant count');
    verify(!$folder->nodeExists('private.txt'), 'Private note was exposed');
    verify($folder->nodeExists('bridge.csv') === $allowed, 'Wrong file visibility for ' . $recipient);
    if (!$allowed) {
        try {
            $folder->get('bridge.csv');
            throw new RuntimeException('Unapproved read');
        } catch (\OCP\Files\NotFoundException $expected) {
            // An unapproved account cannot open the file by name.
        }
    } else {
        $file = $folder->get('bridge.csv');
        verify($file->getContent() === $current, 'Changed bridge data');
        verify($file->getOwner()->getUID() === 'river', 'Owner changed');
        verify(!$file->isUpdateable() && !$file->isShareable(), 'Read-only grant widened');
        try {
            $file->putContent("Forbidden change");
            throw new RuntimeException("Read-only grant allowed a write");
        } catch (\OCP\Files\NotPermittedException $expected) {
            // The provider has to reject the write even if a client offers an edit option.
        }
    }
}
echo 'verified ' . $stage;
