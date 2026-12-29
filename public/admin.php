<?php
require __DIR__.'/../lib/db.php';
session_set_cookie_params(['lifetime'=>0,'path'=>'/','secure'=>true,'httponly'=>true,'samesite'=>'Strict']);
session_start();
header('X-Robots-Tag: noindex, nofollow'); header('Cache-Control: no-store');
$db=eih_db(); $hash=eih_setting('admin_hash'); $msg='';
function h($s){ return htmlspecialchars((string)$s,ENT_QUOTES,'UTF-8'); }
if(empty($_SESSION['csrf'])) $_SESSION['csrf']=bin2hex(random_bytes(16));
$csrf_ok=isset($_POST['csrf']) && hash_equals($_SESSION['csrf'],$_POST['csrf']);
$ip=eih_ip(); $fails=(int)eih_setting('fail_'.$ip);
if(!$hash && $_SERVER['REQUEST_METHOD']==='POST' && $csrf_ok && isset($_POST['newpass'])){
  if(mb_strlen($_POST['newpass'])<10) $msg='كلمة السر لازم 10 حروف على الأقل';
  elseif($_POST['newpass']!==($_POST['newpass2']??'')) $msg='كلمتين السر مش زي بعض';
  else { eih_setting('admin_hash',password_hash($_POST['newpass'],PASSWORD_DEFAULT)); $_SESSION['ok']=1; header('Location: admin.php'); exit; }
}
if($hash && $_SERVER['REQUEST_METHOD']==='POST' && $csrf_ok && isset($_POST['pass'])){
  if($fails>=10) $msg='اتقفل الدخول من الجهاز ده بعد محاولات كتير غلط.';
  elseif(password_verify($_POST['pass'],$hash)){ session_regenerate_id(true); $_SESSION['ok']=1; eih_setting('fail_'.$ip,'0'); header('Location: admin.php'); exit; }
  else { eih_setting('fail_'.$ip,(string)($fails+1)); $msg='كلمة السر غلط'; }
}
if(isset($_GET['out'])){ session_destroy(); header('Location: admin.php'); exit; }
$T=['rfqs'=>'الطلبيات','signups'=>'طلبات الاشتراك','alerts'=>'التنبيهات'];
$ST=['new'=>'جديد','contacted'=>'اتواصلنا','done'=>'خلص','spam'=>'مش جاد'];
if(!empty($_SESSION['ok']) && $_SERVER['REQUEST_METHOD']==='POST' && $csrf_ok && isset($_POST['tbl'],$_POST['id'],$_POST['st']) && isset($T[$_POST['tbl']],$ST[$_POST['st']])){
  $db->prepare('UPDATE '.$_POST['tbl'].' SET status=? WHERE id=?')->execute([$_POST['st'],(int)$_POST['id']]); header('Location: admin.php?t='.$_POST['tbl']); exit;
}
$t=$_GET['t']??'rfqs'; if(!isset($T[$t])) $t='rfqs';
if(!empty($_SESSION['ok']) && isset($_GET['csv'])){
  header('Content-Type: text/csv; charset=utf-8'); header('Content-Disposition: attachment; filename="eih-'.$t.'-'.date('Ymd').'.csv"');
  $o=fopen('php://output','w'); fwrite($o,"\xEF\xBB\xBF"); $rows=$db->query("SELECT * FROM $t ORDER BY id DESC")->fetchAll(PDO::FETCH_ASSOC);
  if($rows){ unset($rows[0]['ip']); fputcsv($o,array_keys($rows[0])); } foreach($rows as $r){ unset($r['ip']); fputcsv($o,$r);} exit;
}
?><!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>لوحة Egypt Industrial Hub</title>
<style>body{margin:0;font:15px/1.6 Tahoma,"Segoe UI",sans-serif;background:#f3f4f6;color:#0f1420}header{background:#0a1438;color:#fff;padding:14px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}header b{font-size:18px}header a{color:#fff}main{padding:20px;max-width:1300px;margin:auto}.tabs a{display:inline-block;padding:8px 16px;border-radius:99px;background:#fff;margin:0 0 12px 6px;text-decoration:none;color:#0a1438;border:1px solid #dde}.tabs a.on{background:#e3121b;color:#fff;border-color:#e3121b}table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden}th,td{padding:9px 10px;border-bottom:1px solid #eee;text-align:start;vertical-align:top;font-size:14px}th{background:#eef1f8}.box{max-width:380px;margin:60px auto;background:#fff;padding:26px;border-radius:16px}input,select,button{font:inherit;padding:9px 12px;border-radius:10px;border:1px solid #ccd;width:100%;box-sizing:border-box;margin:6px 0}button{background:#e3121b;color:#fff;border:0;cursor:pointer}td form{display:flex;gap:4px}td select,td button{width:auto;margin:0;padding:4px 8px}.m{color:#b8241c}.st-new{color:#e3121b;font-weight:bold}</style></head><body>
<?php if(empty($_SESSION['ok'])): ?>
<div class="box"><h2>لوحة Egypt Industrial Hub</h2><?php if($msg) echo '<p class="m">'.h($msg).'</p>'; ?>
<form method="post"><input type="hidden" name="csrf" value="<?=h($_SESSION['csrf'])?>">
<?php if(!$hash): ?><p>أول دخول: اختار كلمة سر للوحة (10 حروف على الأقل).</p><input type="password" name="newpass" placeholder="كلمة السر" required autocomplete="new-password"><input type="password" name="newpass2" placeholder="كلمة السر تاني" required autocomplete="new-password"><button>احفظ وادخل</button>
<?php else: ?><input type="password" name="pass" placeholder="كلمة السر" required autocomplete="current-password" autofocus><button>دخول</button><?php endif; ?>
</form></div>
<?php else:
$cnt=[]; foreach($T as $k=>$v){ $cnt[$k]=(int)$db->query("SELECT COUNT(*) FROM $k WHERE status='new'")->fetchColumn(); }
$rows=$db->query("SELECT * FROM $t ORDER BY id DESC LIMIT 500")->fetchAll(PDO::FETCH_ASSOC);
$cols=['rfqs'=>['created'=>'التاريخ','product'=>'المنتج','sector'=>'القطاع','qty'=>'الكمية','gov'=>'المحافظة','details'=>'التفاصيل','name'=>'الاسم','company'=>'الشركة','phone'=>'الموبايل','email'=>'الإيميل','reach'=>'هتوصل لـ'],
 'signups'=>['created'=>'التاريخ','kind'=>'النوع','plan'=>'الباقة','period'=>'المدة','company'=>'الشركة','name'=>'الاسم','phone'=>'الموبايل','email'=>'الإيميل','sector'=>'القطاع','notes'=>'ملاحظات'],
 'alerts'=>['created'=>'التاريخ','sector'=>'القطاع','name'=>'الاسم','phone'=>'الموبايل','email'=>'الإيميل']][$t]; ?>
<header><b>لوحة Egypt Industrial Hub</b><a href="/" target="_blank">الموقع</a><a href="?out=1" style="margin-inline-start:auto">خروج</a></header>
<main><div class="tabs"><?php foreach($T as $k=>$v) echo '<a class="'.($k===$t?'on':'').'" href="?t='.$k.'">'.h($v).' ('.$cnt[$k].' جديد)</a>'; ?><a href="?t=<?=$t?>&csv=1">⬇ Excel</a></div>
<table><tr><th>#</th><?php foreach($cols as $c) echo '<th>'.h($c).'</th>'; ?><th>الحالة</th></tr>
<?php if(!$rows) echo '<tr><td colspan="20">لسه مفيش حاجة هنا.</td></tr>';
foreach($rows as $r){ echo '<tr><td>'.(int)$r['id'].'</td>'; foreach($cols as $k=>$c){ $v=$r[$k]; if($k==='created') $v=date('Y-m-d H:i',strtotime($v)+7200); echo '<td>'.nl2br(h($v)).'</td>'; }
 echo '<td><form method="post"><input type="hidden" name="csrf" value="'.h($_SESSION['csrf']).'"><input type="hidden" name="tbl" value="'.$t.'"><input type="hidden" name="id" value="'.(int)$r['id'].'"><select name="st">'; foreach($ST as $sk=>$sv) echo '<option value="'.$sk.'"'.($r['status']===$sk?' selected':'').'>'.h($sv).'</option>'; echo '</select><button>حفظ</button></form></td></tr>'; } ?>
</table></main><?php endif; ?></body></html>
