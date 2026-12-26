from pathlib import Path
p=Path("app/src/main/java/com/nosa/licensemanager/MainActivity.java")
s=p.read_text(encoding="utf-8")
start=s.find("    private void restoreEncryptedBackup(byte[] encrypted,String password)throws Exception{")
end=s.find("    private void restorePrefs(", start)
if start < 0 or end < 0: raise SystemExit("restore method boundaries not found")
replacement=r'''    private void restoreEncryptedBackup(byte[] encrypted,String password)throws Exception{
        byte[] archive=decryptBackup(encrypted,password);
        java.io.File dir=new java.io.File(getCacheDir(),"restore_"+System.currentTimeMillis());
        if(!dir.mkdirs())throw new IllegalStateException("ساخت فضای موقت بازیابی ممکن نشد.");
        java.io.File temp=new java.io.File(dir,"database.sqlite");
        java.io.File rollback=new java.io.File(dir,"database.previous");
        org.json.JSONObject prefs=null;boolean gotDb=false;
        try{
            try(java.util.zip.ZipInputStream z=new java.util.zip.ZipInputStream(new java.io.ByteArrayInputStream(archive))){
                java.util.zip.ZipEntry e;byte[] b=new byte[8192];
                while((e=z.getNextEntry())!=null){
                    if(e.isDirectory())continue;
                    if(e.getName().equals("database.sqlite")){
                        try(java.io.FileOutputStream o=new java.io.FileOutputStream(temp)){
                            int n;while((n=z.read(b))!=-1){if(temp.length()+n>100L*1024*1024)throw new IllegalArgumentException("پایگاه اطلاعاتی پشتیبان بیش از حد بزرگ است.");o.write(b,0,n);}
                        }gotDb=true;
                    }else if(e.getName().equals("preferences.json")){
                        java.io.ByteArrayOutputStream o=new java.io.ByteArrayOutputStream();int n;while((n=z.read(b))!=-1)o.write(b,0,n);
                        prefs=new org.json.JSONObject(new String(o.toByteArray(),"UTF-8"));
                    }
                    z.closeEntry();
                }
            }
            if(!gotDb||prefs==null||!temp.exists())throw new IllegalArgumentException("محتوای فایل پشتیبان ناقص است.");
            SQLiteDatabase check=SQLiteDatabase.openDatabase(temp.getAbsolutePath(),null,SQLiteDatabase.OPEN_READONLY);
            boolean valid=false;
            try{
                Cursor c=check.rawQuery("PRAGMA integrity_check",null);
                valid=c.moveToFirst()&&"ok".equalsIgnoreCase(c.getString(0));c.close();
                String[] tables={"customers","products","sales","requests","issuance_history"};
                for(String t:tables){Cursor q=check.rawQuery("SELECT name FROM sqlite_master WHERE type='table' AND name=?",new String[]{t});valid=valid&&q.moveToFirst();q.close();}
            }finally{check.close();}
            if(!valid)throw new IllegalArgumentException("سلامت یا ساختار پایگاه اطلاعاتی پشتیبان تأیید نشد.");

            org.json.JSONObject oldSeller=snapshot(getSharedPreferences("seller_profile",MODE_PRIVATE),false);
            org.json.JSONObject oldIssuer=snapshot(licensePrefs(),true);
            db.close();
            java.io.File target=getDatabasePath("nosa_license_manager.db");
            java.io.File wal=new java.io.File(target+"-wal"),shm=new java.io.File(target+"-shm");
            if(!target.exists())throw new IllegalStateException("پایگاه فعلی برای ایجاد نقطه بازگشت پیدا نشد.");
            java.nio.file.Files.copy(target.toPath(),rollback.toPath(),java.nio.file.StandardCopyOption.REPLACE_EXISTING);
            if(wal.exists()&&!wal.delete())throw new IllegalStateException("بستن فایل موقت پایگاه داده ناموفق بود.");
            if(shm.exists()&&!shm.delete())throw new IllegalStateException("بستن فایل موقت پایگاه داده ناموفق بود.");
            try{
                java.nio.file.Files.copy(temp.toPath(),target.toPath(),java.nio.file.StandardCopyOption.REPLACE_EXISTING);
                db=new DB();db.getWritableDatabase();
                restorePrefs("seller_profile",prefs.optJSONObject("seller_profile"),false);
                restorePrefs("nosa_license_issuer",prefs.optJSONObject("nosa_license_issuer"),true);
                restoreActivationState();
            }catch(Exception restoreFailure){
                try{
                    if(db!=null)db.close();
                    java.nio.file.Files.copy(rollback.toPath(),target.toPath(),java.nio.file.StandardCopyOption.REPLACE_EXISTING);
                    java.io.File newWal=new java.io.File(target+"-wal"),newShm=new java.io.File(target+"-shm");
                    if(newWal.exists())newWal.delete();if(newShm.exists())newShm.delete();
                    db=new DB();db.getWritableDatabase();
                    restorePrefs("seller_profile",oldSeller,false);
                    restorePrefs("nosa_license_issuer",oldIssuer,true);
                    restoreActivationState();
                }catch(Exception rollbackFailure){
                    throw new IllegalStateException("بازیابی کامل نشد و بازگردانی خودکار نیز با خطا روبه‌رو شد. فایل بازگشت اضطراری در حافظه برنامه نگهداری شده است: "+rollback.getAbsolutePath(),rollbackFailure);
                }
                throw new IllegalStateException("بازیابی انجام نشد؛ نسخه قبلی اطلاعات با موفقیت بازگردانده شد.",restoreFailure);
            }
            deleteBackupTemp(dir);
            new AlertDialog.Builder(this).setTitle("بازیابی انجام شد").setMessage("اطلاعات برنامه بازیابی شد. کلید خصوصی فروشنده و تنظیمات ورود در فایل پشتیبان قرار نمی‌گیرند؛ کلید خصوصی روی همین گوشی حفظ می‌شود و در نصب جدید باید از فایل اصلی وارد شود.").setPositiveButton("باشه",(d,w)->showPage("خانه")).show();
        }catch(Exception ex){
            if(db==null)db=new DB();
            deleteBackupTemp(dir);
            throw ex;
        }
    }
'''
s=s[:start]+replacement+s[end:]
# Use synchronous preference commits so the database/preferences transaction can be rolled back reliably.
restore_start=s.find("    private void restorePrefs(")
restore_end=s.find("    private void deleteBackupTemp(",restore_start)
if restore_start<0 or restore_end<0: raise SystemExit("restorePrefs boundaries not found")
rp=s[restore_start:restore_end]
if "e.apply();" not in rp: raise SystemExit("restorePrefs apply marker not found")
rp=rp.replace("e.apply();","if(!e.commit())throw new IllegalStateException(\"ذخیره تنظیمات بازیابی‌شده ناموفق بود.\");")
s=s[:restore_start]+rp+s[restore_end:]
p.write_text(s,encoding="utf-8")
print("Transactional restore hardening applied.")
