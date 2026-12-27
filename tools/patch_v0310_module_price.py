#!/usr/bin/env python3
from pathlib import Path
import sys
root = Path(sys.argv[1])
main = root / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = main.read_text(encoding="utf-8")

# Keep the compile-safe invoice snapshot captures already required by v0.3.9.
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
        for (int i = 0; i < value.length(); i++) {
            if (Character.isDigit(value.charAt(i)) && ++seen >= digits) return i + 1;
        }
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
                        int safeCursor = cursorAfterAmountDigits(formatted, digitsBeforeCursor);
                        edit.setSelection(Math.max(0, Math.min(safeCursor, formatted.length())));
                    }
                } finally {
                    changing = false;
                }
            }
        });
    }
'''
if old not in s: raise SystemExit("Expected original formatter block exactly once")
s=s.replace(old,new,1)

old_loop = '        for(int i=0;i<MODULE_IDS.length;i++){box.addView(text(MODULE_NAMES[i],13,INK,true),lp(-1,28));prices[i]=field("قیمت پایه (تومان)",InputType.TYPE_CLASS_NUMBER);prices[i].setText(formatAmount(getModulePrice(MODULE_IDS[i])));addMoneyFormatter(prices[i]);box.addView(prices[i]);}'
new_loop = '        for(int i=0;i<MODULE_IDS.length;i++){box.addView(text(MODULE_NAMES[i],13,INK,true),lp(-1,28));prices[i]=field("قیمت پایه (تومان)",InputType.TYPE_CLASS_NUMBER);addMoneyFormatter(prices[i]);prices[i].setText(formatAmount(getModulePrice(MODULE_IDS[i])));box.addView(prices[i]);}'
if s.count(old_loop) != 1: raise SystemExit("Module pricing input loop mismatch")
s=s.replace(old_loop,new_loop,1)
main.write_text(s,encoding="utf-8")

gradle = root / "app/build.gradle"
g=gradle.read_text(encoding="utf-8")
if "versionName '0.3.9'" not in g: raise SystemExit("Expected v0.3.9 source version")
g=g.replace("versionCode 11","versionCode 12").replace("versionName '0.3.9'","versionName '0.3.10'")
if "versionName '0.3.10'" not in g: raise SystemExit("Version update failed")
gradle.write_text(g,encoding="utf-8")
print("Applied isolated module-price live formatter and cursor-safety patch; seller settings untouched.")
