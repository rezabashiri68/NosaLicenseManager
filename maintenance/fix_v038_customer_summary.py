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
