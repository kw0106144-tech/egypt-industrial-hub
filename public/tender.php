<?php
// Public tender details for the hub: never contacts, tender number, value or source.
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: public, max-age=600');
$ref=preg_replace('/[^A-Za-z0-9\-]/','',$_GET['ref']??'');
$f=dirname(__DIR__).'/data/td.json';
if($ref===''||!is_file($f)){ http_response_code(404); echo '{"ok":false}'; exit; }
$all=json_decode(file_get_contents($f),true); $t=$all[$ref]??null;
if(!$t){ http_response_code(404); echo '{"ok":false}'; exit; }
echo json_encode(['ok'=>true]+$t,JSON_UNESCAPED_UNICODE);
