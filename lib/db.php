<?php
// Egypt Industrial Hub - storage (SQLite outside the web root)
function eih_db(){
  static $db=null; if($db) return $db;
  $dir=dirname(__DIR__).'/data'; if(!is_dir($dir)) mkdir($dir,0770,true);
  $db=new PDO('sqlite:'.$dir.'/eih.db');
  $db->setAttribute(PDO::ATTR_ERRMODE,PDO::ERRMODE_EXCEPTION);
  $db->exec('PRAGMA journal_mode=WAL');
  $db->exec("CREATE TABLE IF NOT EXISTS rfqs(id INTEGER PRIMARY KEY, created TEXT, product TEXT, sector TEXT, qty TEXT, gov TEXT, details TEXT, deadline TEXT, name TEXT, company TEXT, phone TEXT, email TEXT, reach INTEGER, status TEXT DEFAULT 'new', ip TEXT)");
  $db->exec("CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, created TEXT, sector TEXT, name TEXT, phone TEXT, email TEXT, status TEXT DEFAULT 'new', ip TEXT)");
  $db->exec("CREATE TABLE IF NOT EXISTS signups(id INTEGER PRIMARY KEY, created TEXT, kind TEXT, plan TEXT, period TEXT, company TEXT, name TEXT, phone TEXT, email TEXT, sector TEXT, gov TEXT, notes TEXT, status TEXT DEFAULT 'new', ip TEXT)");
  $db->exec("CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)");
  $db->exec("CREATE TABLE IF NOT EXISTS hits(ip TEXT, t INTEGER)");
  return $db;
}
function eih_ip(){ return hash('sha256',($_SERVER['REMOTE_ADDR']??'').'|eih'); }
function eih_setting($k,$v=null){ $db=eih_db();
  if($v===null){ $s=$db->prepare('SELECT v FROM settings WHERE k=?'); $s->execute([$k]); $r=$s->fetchColumn(); return $r===false?null:$r; }
  $db->prepare('INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)')->execute([$k,$v]); return $v; }
