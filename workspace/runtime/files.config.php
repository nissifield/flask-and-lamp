<?php
$CONFIG = [
    'logfile' => '/tmp/lab.log',
    'skeletondirectory' => '',
    'appstoreenabled' => false,
    'updatechecker' => false,
    'trusted_domains' => ['files.test:18443'],
    'overwritehost' => 'files.test:18443',
    'overwriteprotocol' => 'https',
    'overwrite.cli.url' => 'https://files.test:18443',
    'eurooffice' => [
        'DocumentServerUrl' => 'https://office.test:19443/',
        'jwt_secret' => trim(file_get_contents('/tmp/config/key')),
        'jwt_header' => 'AuthorizationJWT',
    ],
];
