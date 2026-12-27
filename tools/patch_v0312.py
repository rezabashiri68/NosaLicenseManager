#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = main.read_text(encoding="utf-8")

# Preserve the stable v0.3.11 module-pricing behavior.
if "addMoneyFormatter(prices[i]);" in s:
    raise SystemExit("Unexpected live formatter in module pricing")

# Convert only the seller bank-account owner's name to a text field.
old_type = "int type=(i==1?InputType.TYPE_CLASS_PHONE:(i==3?InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS:(i>=7&&i<=10?InputType.TYPE_CLASS_NUMBER:InputType.TYPE_CLASS_TEXT)));"
new_type = "int type=(i==1?InputType.TYPE_CLASS_PHONE:(i==3?InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS:(i>=8&&i<=10?InputType.TYPE_CLASS_NUMBER:InputType.TYPE_CLASS_TEXT)));"
if s.count(old_type) != 1:
    raise SystemExit("Seller field input-type expression mismatch")
s = s.replace(old_type, new_type, 1)

# The real invoice editor is identified by its edit/new-invoice title and keeps
# its action buttons outside the scrollable content.
anchor = '        AlertDialog dlg=new AlertDialog.Builder(this).setTitle(editId<0?"ثبت فاکتور فروش":"ویرایش فاکتور").setView(box).setNegativeButton("انصراف",null).setPositiveButton(editId<0?"ثبت فاکتور":"ذخیره تغییرات",null).create();'
replacement = '''        int invoiceScreenHeightDp=(int)(getResources().getDisplayMetrics().heightPixels/getResources().getDisplayMetrics().density);
        int invoiceScrollHeight=Math.max(220,Math.min(560,invoiceScreenHeightDp-250));
        ScrollView invoiceScroll=new ScrollView(this);
        invoiceScroll.setFillViewport(false);
        invoiceScroll.setVerticalScrollBarEnabled(true);
        invoiceScroll.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);
        invoiceScroll.addView(box,new ScrollView.LayoutParams(-1,-2));
        invoiceScroll.setLayoutParams(new android.view.ViewGroup.LayoutParams(-1,dp(invoiceScrollHeight)));
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle(editId<0?"ثبت فاکتور فروش":"ویرایش فاکتور").setView(invoiceScroll).setNegativeButton("انصراف",null).setPositiveButton(editId<0?"ثبت فاکتور":"ذخیره تغییرات",null).create();'''
if s.count(anchor) != 1:
    raise SystemExit("New/edit invoice dialog anchor mismatch")
s = s.replace(anchor, replacement, 1)

main.write_text(s, encoding="utf-8")

gradle = root / "app/build.gradle"
g = gradle.read_text(encoding="utf-8")
g = g.replace("versionCode 13", "versionCode 14").replace("versionName '0.3.11'", "versionName '0.3.12'")
if "versionCode 14" not in g or "versionName '0.3.12'" not in g:
    raise SystemExit("Version update failed")
gradle.write_text(g, encoding="utf-8")

check = main.read_text(encoding="utf-8")
if "setView(invoiceScroll)" not in check or "invoiceScrollHeight" not in check:
    raise SystemExit("Invoice scroll verification failed")
if new_type not in check:
    raise SystemExit("Seller owner-name text input verification failed")
if "addMoneyFormatter(prices[i]);" in check:
    raise SystemExit("Module pricing formatter unexpectedly enabled")
print("v0.3.12 invoice scroll and seller account-owner text patches applied (stable verifier)")
