<?php
require __DIR__.'/../lib/db.php';
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
function out($a,$c=200){ http_response_code($c); echo json_encode($a,JSON_UNESCAPED_UNICODE); exit; }
if($_SERVER['REQUEST_METHOD']!=='POST') out(['ok'=>false,'error'=>'POST only'],405);
$in=json_decode(file_get_contents('php://input'),true); if(!is_array($in)) out(['ok'=>false,'error'=>'bad request'],400);
if(!empty($in['website'])) out(['ok'=>true]); // honeypot
$db=eih_db(); $ip=eih_ip(); $now=time();
$db->prepare('DELETE FROM hits WHERE t<?')->execute([$now-3600]);
$s=$db->prepare('SELECT COUNT(*) FROM hits WHERE ip=?'); $s->execute([$ip]);
if($s->fetchColumn()>=20) out(['ok'=>false,'error'=>'عدد كبير من الطلبات، جرّب بعد ساعة'],429);
$db->prepare('INSERT INTO hits(ip,t) VALUES(?,?)')->execute([$ip,$now]);
$f=function($k,$max=300) use($in){ $v=trim((string)($in[$k]??'')); $v=preg_replace('/[\x00-\x1F\x7F]/u',' ',$v); return mb_substr($v,0,$max); };
$phone=$f('phone',30); $email=$f('email',120); $name=$f('name',120);
if($email!=='' && !filter_var($email,FILTER_VALIDATE_EMAIL)) out(['ok'=>false,'error'=>'الإيميل مش مظبوط'],422);
if($phone!=='' && !preg_match('/^\+?[0-9 \-]{7,20}$/',$phone)) out(['ok'=>false,'error'=>'رقم الموبايل مش مظبوط'],422);
if($phone==='' && $email==='') out(['ok'=>false,'error'=>'اكتب الموبايل أو الإيميل علشان نوصلك'],422);
$ts=gmdate('c'); $type=$in['type']??'';
if($type==='rfq'){
  $p=$f('product',200); if(mb_strlen($p)<3) out(['ok'=>false,'error'=>'اكتب المنتج أو الخدمة'],422);
  $db->prepare('INSERT INTO rfqs(created,product,sector,qty,gov,details,deadline,name,company,phone,email,reach,ip) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)')
     ->execute([$ts,$p,$f('sector',120),$f('qty',80),$f('gov',10),$f('details',2000),$f('deadline',20),$name,$f('company',160),$phone,$email,(int)($in['reach']??0),$ip]);
  out(['ok'=>true,'id'=>(int)$db->lastInsertId()]);
}
if($type==='alert'){
  $db->prepare('INSERT INTO alerts(created,sector,name,phone,email,ip) VALUES(?,?,?,?,?,?)')->execute([$ts,$f('sector',120),$name,$phone,$email,$ip]);
  out(['ok'=>true]);
}
if($type==='signup'){
  $k=$f('kind',20); if(!in_array($k,['factory','buyer','enterprise'],true)) $k='factory';
  $db->prepare('INSERT INTO signups(created,kind,plan,period,company,name,phone,email,sector,gov,notes,ip) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)')
     ->execute([$ts,$k,$f('plan',60),$f('period',5),$f('company',160),$name,$phone,$email,$f('sector',120),$f('gov',10),$f('notes',1000),$ip]);
  out(['ok'=>true]);
}
out(['ok'=>false,'error'=>'unknown type'],400);
