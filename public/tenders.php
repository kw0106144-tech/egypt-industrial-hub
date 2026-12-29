<?php
// Tender library search: public fields only (no contacts, numbers, values or sources).
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: public, max-age=120');
$f=dirname(__DIR__).'/data/tall.json'; if(!is_file($f)){ http_response_code(503); echo '{"ok":false}'; exit; }
$cache=sys_get_temp_dir().'/eih_tall2_'.filemtime($f).'.ser';
if(is_file($cache)) $D=unserialize(file_get_contents($cache)); else { $D=json_decode(file_get_contents($f),true); @file_put_contents($cache,serialize($D)); }
$rows=$D['rows']; $q=mb_strtolower(trim($_GET['q']??'')); $rg=$_GET['region']??''; $cc=$_GET['country']??''; $sec=$_GET['sector']??''; $st=$_GET['st']??'o';
$lg=$_GET['lang']??''; $en=($lg==='en'||$lg==='fr');
$page=max(0,(int)($_GET['page']??0)); $per=min(50,max(5,(int)($_GET['per']??15)));
$fa=['region'=>[],'sector'=>[],'country'=>[]]; $cnt=['o'=>0,'c'=>0]; $out=[];
foreach($rows as $r){
  if($q!=='' && mb_strpos(mb_strtolower($r[1].' '.$r[2].' '.($r[9]??'').' '.($r[10]??'')),$q)===false) continue;
  if($rg!=='' && $r[4]!==$rg) continue;
  $cnt[$r[8]]++;
  if($st!=='all' && $r[8]!==$st) continue;
  $fa['region'][$r[4]]=($fa['region'][$r[4]]??0)+1;
  if($cc!=='' && $r[3]!==$cc) continue;
  if($sec!=='' && $r[5]!==$sec) { $fa['country'][$r[3]]=($fa['country'][$r[3]]??0)+1; continue; }
  $fa['country'][$r[3]]=($fa['country'][$r[3]]??0)+1; $fa['sector'][$r[5]]=($fa['sector'][$r[5]]??0)+1;
  if($en){ if(!empty($r[9])) $r[1]=$r[9]; if(!empty($r[10])) $r[2]=$r[10]; }
  $out[]=array_slice($r,0,9);
}
arsort($fa['sector']); arsort($fa['country']);
echo json_encode(['ok'=>true,'updated'=>$D['updated'],'total'=>count($out),'open'=>$cnt['o'],'closed'=>$cnt['c'],'facets'=>$fa,'items'=>array_slice($out,$page*$per,$per)],JSON_UNESCAPED_UNICODE);
