from pathlib import Path
p=Path("app/src/main/java/com/nosa/licensemanager/MainActivity.java")
s=p.read_text(encoding="utf-8")

# Fix the customer summary method signature used by the v0.3.8 patch.
a="private void showCustomerLicenseSummary(long customerDbId,EditText customerNameField){"
b="private void showCustomerLicenseSummary(long customerDbId,String customerName){"
if a in s:
    s=s.replace(a,b,1)
a='setTitle("وضعیت مجوز — "+customerNameField.getText().toString())'
b='setTitle("وضعیت مجوز — "+customerName)'
if a in s:
    s=s.replace(a,b,1)


# Display license and issuance-history dates in Jalali form without changing
# the signed ISO/UTC values stored in the license or entitlement.
start=s.index("    private void showCustomerLicenseSummary(")
end=s.index("    private void recordIssuanceHistory()", start)
replacement=r'''    private String displayJalaliDate(String value){
        if(value==null||value.trim().isEmpty())return "—";
        String raw=value.trim();
        if(raw.length()<10)return raw;
        String jalali=isoToJalali(raw.substring(0,10));
        if(raw.length()>10){
            String time=raw.substring(10).trim();
            if(time.startsWith("T"))time=time.substring(1);
            if(time.endsWith("Z"))time=time.substring(0,time.length()-1);
            if(time.length()>8)time=time.substring(0,8);
            if(!time.isEmpty())return jalali+"  "+time;
        }
        return jalali;
    }
    private void showCustomerLicenseSummary(long customerDbId,String customerName){
        String customerId="CUS-"+customerDbId;
        String raw=licensePrefs().getString(entitlementKey(customerId,"data"),"");
        int max=0,registered=0;
        String packageName="—",termType="",expiry=null,updates=null;
        String status="مجوز ثبت‌شده‌ای برای این مشتری پیدا نشد.";
        try{
            if(!raw.isEmpty()){
                org.json.JSONObject data=new org.json.JSONObject(raw);
                max=data.optInt("maxDevices",0);
                org.json.JSONArray devices=data.optJSONArray("fingerprints");
                registered=devices==null?0:devices.length();
                packageName=data.optString("packageName","—");
                termType=data.optString("termType","");
                expiry=data.isNull("expiresAtUtc")?null:data.optString("expiresAtUtc",null);
                updates=data.isNull("updatesUntilUtc")?null:data.optString("updatesUntilUtc",null);
                status="بسته: "+packageName;
            }
        }catch(Exception ignored){}
        Cursor h=db.getReadableDatabase().rawQuery("SELECT COUNT(*),MAX(issued_at) FROM issuance_history WHERE customer_id=?",new String[]{customerId});
        int issues=0;String last="—";
        if(h.moveToFirst()){issues=h.getInt(0);last=h.getString(1)==null?"—":displayJalaliDate(h.getString(1));}
        h.close();
        StringBuilder message=new StringBuilder(status);
        if(!raw.isEmpty()){
            message.append("\nنوع مجوز: ").append("Perpetual".equals(termType)?"دائمی":"اشتراکی");
            message.append("\nپایان اعتبار: ").append("Perpetual".equals(termType)?"بدون انقضا":displayJalaliDate(expiry));
            message.append("\nپایان به‌روزرسانی: ").append(displayJalaliDate(updates));
        }
        message.append("\nظرفیت مجاز: ").append(max==0?"—":max);
        message.append("\nدستگاه‌های ثبت‌شده: ").append(registered);
        message.append("\nظرفیت باقی‌مانده: ").append(max==0?"—":Math.max(0,max-registered));
        message.append("\nدفعات صدور: ").append(issues);
        message.append("\nآخرین صدور: ").append(last);
        Cursor history=db.getReadableDatabase().rawQuery("SELECT product,device_count,issued_at FROM issuance_history WHERE customer_id=? ORDER BY id DESC LIMIT 10",new String[]{customerId});
        StringBuilder historyText=new StringBuilder(message).append("\n\nسوابق اخیر صدور:");
        if(!history.moveToFirst())historyText.append("\nسابقه‌ای ثبت نشده است.");
        else do{
            historyText.append("\n• ").append(history.getString(0)).append(" — ")
                .append(history.getInt(1)).append(" دستگاه — ")
                .append(displayJalaliDate(history.getString(2)));
        }while(history.moveToNext());
        history.close();
        new AlertDialog.Builder(this).setTitle("وضعیت مجوز — "+customerName)
            .setMessage(historyText.toString()).setPositiveButton("باشه",null).show();
    }
'''
s=s[:start]+replacement+s[end:]

# Expose the existing-license device-add flow in the Licenses page.
needle='            action("۲. واردکردن فایل درخواست دستگاه (.ncar)","⇧",()->pickActivationRequest());'
replacement='            action("افزودن دستگاه به مجوز موجود","＋",()->pickExistingLicense());\n'+needle
if 'action("افزودن دستگاه به مجوز موجود"' not in s:
    if needle not in s:
        raise SystemExit("Could not locate the license-page activation-request action")
    s=s.replace(needle,replacement,1)

# A persistent, larger prompt keeps the verified existing .ncl in memory.
needle='''    private void pickExistingLicense(){
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");startActivityForResult(i,PICK_EXISTING_LICENSE);
    }'''
replacement='''    private void showDeviceRequestPrompt(String message){
        TextView body=text(message,18,INK,true);
        body.setGravity(Gravity.RIGHT|Gravity.CENTER_VERTICAL);
        body.setLineSpacing(dp(5),1.0f);
        body.setPadding(dp(20),dp(18),dp(20),dp(18));
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("انتخاب درخواست دستگاه دوم")
            .setView(body).setCancelable(false)
            .setPositiveButton("انتخاب فایل درخواست",(d,w)->{pendingActivationRequest=null;pickActivationRequest();})
            .setNegativeButton("انصراف",(d,w)->{pendingTemplateLicense=null;pendingAdditionalDeviceIssue=false;pendingActivationRequest=null;})
            .create();
        dlg.show();
        if(dlg.getWindow()!=null)dlg.getWindow().setLayout((int)(getResources().getDisplayMetrics().widthPixels*0.90),-2);
    }
    private void pickExistingLicense(){
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");startActivityForResult(i,PICK_EXISTING_LICENSE);
    }'''
if 'private void showDeviceRequestPrompt(String message)' not in s:
    if needle not in s: raise SystemExit("Could not locate pickExistingLicense insertion point")
    s=s.replace(needle,replacement,1)

# Duplicate requests offer immediate retry without reselecting the original .ncl.
a='''        if(req.licenseId.equals(lic.licenseId)){toast("این درخواست متعلق به همان شناسه رایانه قبلی است؛ برای رایانه جدید باید فایل درخواست مستقل داشته باشی.");return;}'''
b='''        if(req.licenseId.equals(lic.licenseId)){
            showDeviceRequestPrompt("این فایل متعلق به همان رایانه قبلی است. برای افزودن رایانه جدید، فایل درخواست مستقل آن رایانه را انتخاب کن.");
            return;
        }'''
if a in s: s=s.replace(a,b,1)
elif b not in s: raise SystemExit("Could not locate same-license duplicate check")

a='''        if(combined.contains(req.fingerprint)){toast("این دستگاه قبلاً در مجوز ثبت شده است.");return;}
        if(combined.size()>=lic.maxDevices){toast("ظرفیت مجوز تکمیل است؛ امکان افزودن دستگاه دیگر وجود ندارد.");pendingTemplateLicense=null;return;}'''
b='''        if(combined.contains(req.fingerprint)){
            showDeviceRequestPrompt("این دستگاه قبلاً در مجوز ثبت شده است. اگر رایانه دیگری مدنظر است، فایل درخواست همان رایانه را انتخاب کن.");
            return;
        }
        if(combined.size()>=lic.maxDevices){
            pendingTemplateLicense=null;
            new AlertDialog.Builder(this).setTitle("ظرفیت مجوز تکمیل است")
                .setMessage("تعداد دستگاه‌های ثبت‌شده به سقف مجاز این مجوز رسیده است؛ امکان افزودن دستگاه دیگری وجود ندارد.")
                .setPositiveButton("باشه",null).show();
            return;
        }'''
if a in s: s=s.replace(a,b,1)
elif b not in s: raise SystemExit("Could not locate duplicate fingerprint/capacity checks")

# Replace the short-lived Toast after verifying the selected .ncl.
a='''                toast("امضای مجوز قبلی معتبر است. حالا فایل درخواست رایانه جدید را انتخاب کن.");pickActivationRequest();'''
b='''                showDeviceRequestPrompt("امضای مجوز قبلی با موفقیت تأیید شد. حالا فایل درخواست فعال‌سازی رایانه جدید با پسوند .ncar را انتخاب کن.");'''
if a in s: s=s.replace(a,b,1)
elif b not in s: raise SystemExit("Could not locate existing-license success Toast")

p.write_text(s,encoding="utf-8")
print("Customer summary compatibility checked; add-device retry and readable persistent prompt applied.")
