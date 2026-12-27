#!/usr/bin/env python3
from pathlib import Path
import sys
root = Path(sys.argv[1])
main = root / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = main.read_text(encoding="utf-8")

# Retain the compile-safe invoice snapshot captures used by v0.3.9.
anchor = '        AlertDialog dlg=new AlertDialog.Builder(this).setTitle(editId<0?"ثبت فاکتور فروش":"ویرایش فاکتور").setView(box).setNegativeButton("انصراف",null).setPositiveButton(editId<0?"ثبت فاکتور":"ذخیره تغییرات",null).create();'
if 'final String originalCustomer=oldCustomer;' not in s:
    if s.count(anchor) != 1: raise SystemExit("Sale dialog anchor mismatch")
    s = s.replace(anchor, '        final String originalCustomer=oldCustomer;\n        final String originalSellerSnapshot=oldSellerSnapshot;\n        final String originalBuyerPhoneSnapshot=oldBuyerPhoneSnapshot;\n        final String originalBuyerAddressSnapshot=oldBuyerAddressSnapshot;\n' + anchor, 1)
    pairs = {
      'String sellerSnapshot=oldSellerSnapshot;':'String sellerSnapshot=originalSellerSnapshot;',
      'selectedCustomer.equals(oldCustomer)&&oldBuyerPhoneSnapshot!=null&&!oldBuyerPhoneSnapshot.isEmpty()?oldBuyerPhoneSnapshot:captureBuyerSnapshot(selectedCustomer)[0]':'selectedCustomer.equals(originalCustomer)&&originalBuyerPhoneSnapshot!=null&&!originalBuyerPhoneSnapshot.isEmpty()?originalBuyerPhoneSnapshot:captureBuyerSnapshot(selectedCustomer)[0]',
      'selectedCustomer.equals(oldCustomer)&&oldBuyerAddressSnapshot!=null&&!oldBuyerAddressSnapshot.isEmpty()?oldBuyerAddressSnapshot:captureBuyerSnapshot(selectedCustomer)[1]':'selectedCustomer.equals(originalCustomer)&&originalBuyerAddressSnapshot!=null&&!originalBuyerAddressSnapshot.isEmpty()?originalBuyerAddressSnapshot:captureBuyerSnapshot(selectedCustomer)[1]'
    }
    for old,new in pairs.items():
        if s.count(old) != 1: raise SystemExit("Snapshot expression mismatch: "+old)
        s=s.replace(old,new,1)

old = '''    private void addMoneyFormatter(EditText edit) {
        edit.addTextChangedListener(new TextWatcher() {
            private boolean changing;
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            public void onTextChanged(CharSequence s, int start, int before, int count) {}
            public void afterTextChanged(Editable e) {
                if (changing) return;
                changing = true;
                long amount = parseAmount(e.toString());
                String formatted = amount == 0 ? "" : formatAmount(amount);
                if (!formatted.equals(e.toString())) {
                    e.replace(0, e.length(), formatted);
                    edit.setSelection(edit.length());
                }
                changing = false;
            }
        });
    }
'''
new = '''    private int countAmountDigits(CharSequence value) {
        int count = 0;
        for (int i = 0; i < value.length(); i++) if (Character.isDigit(value.charAt(i))) count++;
        return count;
    }

    private int cursorAfterAmountDigits(String value, int digits) {
        if (digits <= 0) return 0;
        int seen = 0;
        for (int i = 0; i < value.length(); i++) if (Character.isDigit(value.charAt(i)) && ++seen >= digits) return i + 1;
        return value.length();
    }

    private void addMoneyFormatter(EditText edit) {
        edit.addTextChangedListener(new TextWatcher() {
            private boolean changing;
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            public void onTextChanged(CharSequence s, int start, int before, int count) {}
            public void afterTextChanged(Editable e) {
                if (changing) return;
                changing = true;
                try {
                    String raw = e.toString();
                    int cursor = Math.max(0, Math.min(edit.getSelectionStart(), raw.length()));
                    int digitsBeforeCursor = countAmountDigits(raw.subSequence(0, cursor));
                    long amount = parseAmount(raw);
                    String formatted = amount == 0 ? "" : formatAmount(amount);
                    if (!formatted.equals(raw)) {
                        e.replace(0, e.length(), formatted);
                        edit.setSelection(Math.min(cursorAfterAmountDigits(formatted, digitsBeforeCursor), formatted.length()));
                    }
                } finally {
                    changing = false;
                }
            }
        });
    }
'''
if old in s: s=s.replace(old,new,1)
elif 'private int cursorAfterAmountDigits(' not in s: raise SystemExit("Money formatter block mismatch")

old = '''    private void sellerInfoForm(){
        SharedPreferences sp=getSharedPreferences("seller_profile",MODE_PRIVATE);LinearLayout box=column();pad(box,18,10);
        String[] keys={"name","phone","address","email","national_id","economic_code","bank_name","bank_owner","card_number","account_number","iban","invoice_note"};
        String[] hints={"نام فروشنده / شرکت *","شماره تماس","نشانی","ایمیل","شناسه ملی","کد اقتصادی","نام بانک","نام صاحب حساب","شماره کارت","شماره حساب","شماره شبا","توضیحات پایانی فاکتور"};
        EditText[] fields=new EditText[keys.length];for(int i=0;i<keys.length;i++){int type=(i==1?InputType.TYPE_CLASS_PHONE:(i==3?InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS:(i>=7&&i<=10?InputType.TYPE_CLASS_NUMBER:InputType.TYPE_CLASS_TEXT)));fields[i]=field(hints[i],type);fields[i].setText(sp.getString(keys[i],""));box.addView(fields[i]);}
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("تنظیمات فروشنده").setMessage("اطلاعات این بخش به‌صورت خودکار در فاکتورهای جدید درج می‌شود.").setView(box).setNegativeButton("انصراف",null).setPositiveButton("ذخیره اطلاعات",null).create();dlg.setOnShowListener(v->dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{if(fields[0].getText().toString().trim().isEmpty()){fields[0].setError("نام فروشنده الزامی است.");return;}SharedPreferences.Editor e=sp.edit();for(int i=0;i<keys.length;i++)e.putString(keys[i],fields[i].getText().toString().trim());e.apply();dlg.dismiss();toast("تنظیمات فروشنده ذخیره شد.");}));dlg.show();
    }
'''
new = '''    private void sellerInfoForm(){
        SharedPreferences sp=getSharedPreferences("seller_profile",MODE_PRIVATE);LinearLayout box=column();pad(box,18,10);
        String[] keys={"name","phone","address","email","national_id","economic_code","bank_name","bank_owner","card_number","account_number","iban","invoice_note"};
        String[] hints={"نام فروشنده / شرکت *","شماره تماس","نشانی","ایمیل","شناسه ملی","کد اقتصادی","نام بانک","نام صاحب حساب","شماره کارت","شماره حساب","شماره شبا","توضیحات پایانی فاکتور"};
        EditText[] fields=new EditText[keys.length];for(int i=0;i<keys.length;i++){int type=(i==1?InputType.TYPE_CLASS_PHONE:(i==3?InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS:((i==8||i==9||i==10)?InputType.TYPE_CLASS_NUMBER:InputType.TYPE_CLASS_TEXT)));fields[i]=field(hints[i],type);fields[i].setText(sp.getString(keys[i],""));box.addView(fields[i],lp(-1,58));}
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(false);scroll.setVerticalScrollBarEnabled(true);scroll.addView(box,new ScrollView.LayoutParams(-1,-2));
        int screenDp=(int)(getResources().getDisplayMetrics().heightPixels/getResources().getDisplayMetrics().density);int scrollHeight=Math.max(280,Math.min(520,screenDp-280));
        scroll.setPadding(dp(4),dp(2),dp(4),dp(2));\n        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("تنظیمات فروشنده").setMessage("اطلاعات این بخش به‌صورت خودکار در فاکتورهای جدید درج می‌شود.").setView(scroll).setNegativeButton("انصراف",null).setPositiveButton("ذخیره اطلاعات",null).create();
        dlg.setOnShowListener(v->{if(dlg.getWindow()!=null){dlg.getWindow().setLayout(Math.min(getResources().getDisplayMetrics().widthPixels-dp(32),dp(560)),android.view.WindowManager.LayoutParams.WRAP_CONTENT);}scroll.getLayoutParams().height=dp(scrollHeight);scroll.requestLayout();dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{if(fields[0].getText().toString().trim().isEmpty()){fields[0].setError("نام فروشنده الزامی است.");scroll.smoothScrollTo(0,0);return;}SharedPreferences.Editor e=sp.edit();for(int i=0;i<keys.length;i++)e.putString(keys[i],fields[i].getText().toString().trim());e.apply();dlg.dismiss();toast("تنظیمات فروشنده ذخیره شد.");});});dlg.show();
    }
'''
if old in s: s=s.replace(old,new,1)
elif 'ScrollView scroll=new ScrollView(this);scroll.setFillViewport(false)' not in s: raise SystemExit("Seller form block mismatch")

old = '        for(int i=0;i<MODULE_IDS.length;i++){box.addView(text(MODULE_NAMES[i],13,INK,true),lp(-1,28));prices[i]=field("قیمت پایه (تومان)",InputType.TYPE_CLASS_NUMBER);prices[i].setText(formatAmount(getModulePrice(MODULE_IDS[i])));addMoneyFormatter(prices[i]);box.addView(prices[i]);}'
new = '        for(int i=0;i<MODULE_IDS.length;i++){box.addView(text(MODULE_NAMES[i],13,INK,true),lp(-1,28));prices[i]=field("قیمت پایه (تومان)",InputType.TYPE_CLASS_NUMBER);addMoneyFormatter(prices[i]);prices[i].setText(formatAmount(getModulePrice(MODULE_IDS[i])));box.addView(prices[i]);}'
if old in s: s=s.replace(old,new,1)
elif 'addMoneyFormatter(prices[i]);prices[i].setText' not in s: raise SystemExit("Pricing input loop mismatch")
main.write_text(s,encoding="utf-8")

gradle = root / "app/build.gradle"
g=gradle.read_text(encoding="utf-8").replace("versionCode 11","versionCode 12").replace("versionName '0.3.9'","versionName '0.3.10'")
if "versionName '0.3.10'" not in g: raise SystemExit("Version update failed")
gradle.write_text(g,encoding="utf-8")
print("v0.3.10 patches applied")

# Rebuild trigger: verification now checks the ASCII live-formatter method name.
