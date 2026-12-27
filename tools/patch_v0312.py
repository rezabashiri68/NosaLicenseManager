#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = main.read_text(encoding="utf-8")

# Keep the stable v0.3.11 module-pricing behavior: no live formatter on module prices.
if "addMoneyFormatter(prices[i]);" in s:
    raise SystemExit("Unexpected live formatter in module pricing; refusing to alter pricing behavior")

# The seller account owner's name is text, while card/account/IBAN remain numeric.
old_type = "int type=(i==1?InputType.TYPE_CLASS_PHONE:(i==3?InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS:(i>=7&&i<=10?InputType.TYPE_CLASS_NUMBER:InputType.TYPE_CLASS_TEXT)));"
new_type = "int type=(i==1?InputType.TYPE_CLASS_PHONE:(i==3?InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS:(i>=8&&i<=10?InputType.TYPE_CLASS_NUMBER:InputType.TYPE_CLASS_TEXT)));"
if s.count(old_type) != 1:
    raise SystemExit("Seller field input-type expression mismatch")
s = s.replace(old_type, new_type, 1)

# Make only the new-invoice dialog scrollable; keep the dialog action buttons fixed and visible.
start = s.find("    private void saleForm()")
end = s.find("    private void requestForm()", start)
if start < 0 or end < 0:
    raise SystemExit("Sale form method boundaries not found")
sale = s[start:end]
old_dialog = '''        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("ثبت فروش آزمایشی").setView(box)
            .setNegativeButton("انصراف",null).setPositiveButton("ثبت فروش",null).create();'''
new_dialog = '''        ScrollView invoiceScroll=new ScrollView(this);
        invoiceScroll.setFillViewport(false);
        invoiceScroll.setVerticalScrollBarEnabled(true);
        invoiceScroll.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);
        invoiceScroll.addView(box,new ScrollView.LayoutParams(-1,-2));
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("ثبت فروش آزمایشی").setView(invoiceScroll)
            .setNegativeButton("انصراف",null).setPositiveButton("ثبت فروش",null).create();'''
if sale.count(old_dialog) != 1:
    raise SystemExit("Invoice dialog anchor mismatch")
sale = sale.replace(old_dialog, new_dialog, 1)
old_show = "        dlg.show();\n    }\n"
new_show = '''        dlg.setOnShowListener(v->{
            int screenHeightDp=(int)(getResources().getDisplayMetrics().heightPixels/getResources().getDisplayMetrics().density);
            int scrollHeight=Math.max(220,Math.min(560,screenHeightDp-230));
            if(dlg.getWindow()!=null){
                dlg.getWindow().setLayout(Math.min(getResources().getDisplayMetrics().widthPixels-dp(32),dp(560)),android.view.WindowManager.LayoutParams.WRAP_CONTENT);
            }
            invoiceScroll.getLayoutParams().height=dp(scrollHeight);
            invoiceScroll.requestLayout();
        });
        dlg.show();
    }
'''
if sale.count(old_show) != 1:
    raise SystemExit("Invoice dialog show anchor mismatch")
sale = sale.replace(old_show, new_show, 1)
s = s[:start] + sale + s[end:]

main.write_text(s, encoding="utf-8")

gradle = root / "app/build.gradle"
g = gradle.read_text(encoding="utf-8")
g = g.replace("versionCode 13", "versionCode 14").replace("versionName '0.3.11'", "versionName '0.3.12'")
if "versionCode 14" not in g or "versionName '0.3.12'" not in g:
    raise SystemExit("Version update failed")
gradle.write_text(g, encoding="utf-8")

# Final source assertions before compilation.
check = main.read_text(encoding="utf-8")
if "setView(invoiceScroll)" not in check or "invoiceScroll.getLayoutParams().height=dp(scrollHeight)" not in check:
    raise SystemExit("Invoice scroll verification failed")
if new_type not in check:
    raise SystemExit("Seller owner-name text input verification failed")
if "addMoneyFormatter(prices[i]);" in check:
    raise SystemExit("Module price formatter unexpectedly enabled")
print("v0.3.12 invoice scroll and seller account-owner text patches applied")
