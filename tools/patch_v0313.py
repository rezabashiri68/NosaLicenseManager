#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = main.read_text(encoding="utf-8")

# 1) Force the bank-owner field to be a real text editor. Keep card/account/IBAN numeric.
old = 'fields[i]=field(hints[i],type);fields[i].setText(sp.getString(keys[i],""));box.addView(fields[i]);'
new = 'fields[i]=field(hints[i],type);if(i==7){fields[i].setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_WORDS);}fields[i].setText(sp.getString(keys[i],""));box.addView(fields[i]);'
if s.count(old) != 1:
    raise SystemExit("Seller field construction anchor mismatch")
s = s.replace(old, new, 1)

# 2) Make module pricing content scrollable; keep dialog actions outside the scroll view.
old = '''        new AlertDialog.Builder(this).setTitle("مدیریت قیمت‌گذاری ماژول‌ها").setMessage("قیمت‌ها از این بخش مدیریت می‌شوند؛ فاکتورهای ثبت‌شده با قیمت زمان صدور ثابت می‌مانند.").setView(box).setNegativeButton("انصراف",null).setPositiveButton("ذخیره قیمت‌ها",(d,w)->{SQLiteDatabase dbw=db.getWritableDatabase();dbw.beginTransaction();try{for(int i=0;i<MODULE_IDS.length;i++){ContentValues v=new ContentValues();v.put("module_id",MODULE_IDS[i]);v.put("module_name",MODULE_NAMES[i]);v.put("price",String.valueOf(parseAmount(prices[i].getText().toString())));dbw.insertWithOnConflict("module_prices",null,v,SQLiteDatabase.CONFLICT_REPLACE);}dbw.setTransactionSuccessful();toast("قیمت ماژول‌ها ذخیره شد.");}finally{dbw.endTransaction();}}).show();'''
new = '''        ScrollView pricingScroll=new ScrollView(this);pricingScroll.setFillViewport(false);pricingScroll.setVerticalScrollBarEnabled(true);pricingScroll.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);pricingScroll.addView(box,new ScrollView.LayoutParams(-1,-2));
        int pricingScreenDp=(int)(getResources().getDisplayMetrics().heightPixels/getResources().getDisplayMetrics().density);int pricingScrollHeight=Math.max(240,Math.min(520,pricingScreenDp-260));pricingScroll.setLayoutParams(new android.view.ViewGroup.LayoutParams(-1,dp(pricingScrollHeight)));
        LinearLayout pricingPanel=column();pricingPanel.addView(pricingScroll,new LinearLayout.LayoutParams(-1,dp(pricingScrollHeight)));
        new AlertDialog.Builder(this).setTitle("مدیریت قیمت‌گذاری ماژول‌ها").setMessage("قیمت‌ها از این بخش مدیریت می‌شوند؛ فاکتورهای ثبت‌شده با قیمت زمان صدور ثابت می‌مانند.").setView(pricingPanel).setNegativeButton("انصراف",null).setPositiveButton("ذخیره قیمت‌ها",(d,w)->{SQLiteDatabase dbw=db.getWritableDatabase();dbw.beginTransaction();try{for(int i=0;i<MODULE_IDS.length;i++){ContentValues v=new ContentValues();v.put("module_id",MODULE_IDS[i]);v.put("module_name",MODULE_NAMES[i]);v.put("price",String.valueOf(parseAmount(prices[i].getText().toString())));dbw.insertWithOnConflict("module_prices",null,v,SQLiteDatabase.CONFLICT_REPLACE);}dbw.setTransactionSuccessful();toast("قیمت ماژول‌ها ذخیره شد.");}finally{dbw.endTransaction();}}).show();'''
if s.count(old) != 1:
    raise SystemExit("Module pricing dialog anchor mismatch")
s = s.replace(old, new, 1)

# 3) Replace invoice preview/print with load-aware WebView preview and print.
start = s.find("    private void printInvoice(long id){")
end = s.find("    private String esc(String s)", start)
if start < 0 or end < 0:
    raise SystemExit("Invoice print method boundaries not found")
method = r'''    private void printInvoice(long id){
        Cursor c=db.getReadableDatabase().rawQuery("SELECT invoice_no,customer,product,amount,invoice_date,quantity,unit_price,subtotal,discount_type,discount_value,modules,payment_status,paid_amount,seller_snapshot,buyer_phone_snapshot,buyer_address_snapshot FROM sales WHERE id=?",new String[]{String.valueOf(id)});
        if(!c.moveToFirst()){c.close();toast("فاکتور پیدا نشد.");return;}
        String no=c.getString(0),customer=c.getString(1),product=c.getString(2),amount=c.getString(3),date=c.getString(4),qty=c.getString(5),unit=c.getString(6),subtotal=c.getString(7),discountType=c.getString(8),discountValue=c.getString(9),modules=c.getString(10),paymentStatus=c.getString(11),paidAmount=c.getString(12),sellerSnapshot=c.getString(13),buyerPhoneSnapshot=c.getString(14),buyerAddressSnapshot=c.getString(15);c.close();
        org.json.JSONObject sellerData;
        try{sellerData=new org.json.JSONObject(sellerSnapshot==null?"{}":sellerSnapshot);}catch(Exception ex){sellerData=new org.json.JSONObject();}
        if(sellerData.length()==0)sellerData=captureSellerSnapshot();
        String seller=sellerData.optString("name","").trim();
        if(seller.isEmpty()){toast("ابتدا تنظیمات فروشنده را تکمیل کن.");sellerInfoForm();return;}
        String[] buyerNow=captureBuyerSnapshot(customer);
        String buyerPhone=buyerPhoneSnapshot==null||buyerPhoneSnapshot.isEmpty()?buyerNow[0]:buyerPhoneSnapshot;
        String buyerAddress=buyerAddressSnapshot==null||buyerAddressSnapshot.isEmpty()?buyerNow[1]:buyerAddressSnapshot;
        StringBuilder moduleRows=new StringBuilder();
        try{org.json.JSONArray a=new org.json.JSONArray(modules);for(int i=0;i<a.length();i++){String m=a.optString(i);for(int j=0;j<MODULE_IDS.length;j++)if(MODULE_IDS[j].equals(m))moduleRows.append("<li>").append(esc(MODULE_NAMES[j])).append("</li>");}}catch(Exception ignored){}
        String discountLabel="بدون تخفیف";
        try{int dt=Integer.parseInt(discountType);discountLabel=dt==1?discountValue+" درصد":dt==2?formatAmount(parseAmount(discountValue))+" تومان":"بدون تخفیف";}catch(Exception ignored){}
        StringBuilder sellerDetails=new StringBuilder();
        String[][] extra={{"ایمیل","email"},{"شناسه ملی","national_id"},{"کد اقتصادی","economic_code"},{"نام بانک","bank_name"},{"صاحب حساب","bank_owner"},{"شماره کارت","card_number"},{"شماره حساب","account_number"},{"شماره شبا","iban"}};
        for(String[] item:extra){String value=sellerData.optString(item[1],"").trim();if(!value.isEmpty())sellerDetails.append("<p><b>").append(item[0]).append(":</b> ").append(esc(value)).append("</p>");}
        String note=sellerData.optString("invoice_note","").trim();
        String html="<html><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width, initial-scale=1'><style>"
            +"@page{size:A4;margin:16mm;}html,body{margin:0;padding:0;background:#fff;color:#20242b;font-family:sans-serif;direction:rtl;}"
            +"body{font-size:12pt;line-height:1.7;}h2,h3,h4{margin:10px 0;}p{margin:6px 0;overflow-wrap:anywhere;}"
            +"hr{border:0;border-top:1px solid #bbb;margin:12px 0;}ul{padding-right:24px;}li{margin:4px 0;}"
            +"table{width:100%;border-collapse:collapse;margin-top:24px;}td{padding:10px 4px;border-top:1px solid #bbb;}"
            +"</style></head><body><h2 style='text-align:center'>فاکتور فروش</h2><h3 style='text-align:center'>"+esc(product)+"</h3><hr>"
            +"<p><b>فروشنده:</b> "+esc(seller)+"</p><p><b>تلفن:</b> "+esc(sellerData.optString("phone","—"))+"</p><p><b>نشانی:</b> "+esc(sellerData.optString("address","—"))+"</p>"
            +sellerDetails+"<hr><p><b>شماره فاکتور:</b> "+esc(no)+"　 <b>تاریخ:</b> "+esc(date)+"</p><p><b>خریدار:</b> "+esc(customer)+"</p>"
            +"<p><b>موبایل خریدار:</b> "+esc(buyerPhone)+"</p><p><b>نشانی خریدار:</b> "+esc(buyerAddress)+"</p>"
            +"<h4>ماژول‌های خریداری‌شده</h4><ul>"+moduleRows+"</ul><p>مبلغ ماژول‌ها: "+formatAmount(parseAmount(subtotal))+" تومان</p>"
            +"<p>تخفیف: "+esc(discountLabel)+"</p><h3>مبلغ نهایی: "+formatAmount(parseAmount(amount))+" تومان</h3>"
            +"<p>وضعیت پرداخت: "+esc(paymentStatus)+" — پرداخت‌شده: "+formatAmount(parseAmount(paidAmount))+" تومان</p>"
            +"<p>مانده: "+formatAmount(Math.max(0,parseAmount(amount)-parseAmount(paidAmount)))+" تومان</p><p>"+esc(note)+"</p>"
            +"<table><tr><td>امضای فروشنده</td><td style='text-align:left'>امضای خریدار</td></tr></table></body></html>";

        WebView web=new WebView(this);
        web.setBackgroundColor(Color.WHITE);
        web.getSettings().setJavaScriptEnabled(false);
        web.getSettings().setDefaultTextEncodingName("UTF-8");
        web.setVisibility(View.INVISIBLE);
        TextView loading=text("در حال آماده‌سازی پیش‌نمایش فاکتور…",14,MUTED,false);
        loading.setGravity(Gravity.CENTER);
        LinearLayout panel=column();
        panel.addView(loading,new LinearLayout.LayoutParams(-1,dp(72)));
        panel.addView(web,new LinearLayout.LayoutParams(-1,dp(500)));
        final boolean[] pageReady={false};
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("پیش‌نمایش فاکتور شماره "+no).setView(panel).setNegativeButton("بستن",null).setPositiveButton("چاپ فاکتور",null).create();
        web.setWebViewClient(new WebViewClient(){
            @Override public void onPageFinished(WebView view,String url){
                pageReady[0]=true;
                loading.setVisibility(View.GONE);
                web.setVisibility(View.VISIBLE);
                if(dlg.isShowing())dlg.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);
            }
            @Override public void onReceivedError(WebView view,int errorCode,String description,String failingUrl){
                loading.setText("بارگذاری پیش‌نمایش ناموفق بود. لطفاً دوباره تلاش کن.");
            }
        });
        dlg.setOnShowListener(v->{
            dlg.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(false);
            dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{
                if(!pageReady[0]){toast("هنوز پیش‌نمایش آماده نشده است.");return;}
                PrintManager pm=(PrintManager)getSystemService(PRINT_SERVICE);
                if(pm==null){toast("سرویس چاپ در دسترس نیست.");return;}
                web.post(()->pm.print("فاکتور-"+no,web.createPrintDocumentAdapter("فاکتور-"+no),
                    new PrintAttributes.Builder().setMediaSize(PrintAttributes.MediaSize.ISO_A4).build()));
            });
        });
        dlg.show();
        if(dlg.getWindow()!=null)dlg.getWindow().setLayout((int)(getResources().getDisplayMetrics().widthPixels*.96),dp(620));
        web.loadDataWithBaseURL("https://nosa.local/",html,"text/html","UTF-8",null);
    }
'''
s = s[:start] + method + s[end:]

# 4) Update version.
gradle = root / "app/build.gradle"
g = gradle.read_text(encoding="utf-8")
g = g.replace("versionCode 14", "versionCode 15").replace("versionName '0.3.12'", "versionName '0.3.13'")
if "versionCode 15" not in g or "versionName '0.3.13'" not in g:
    raise SystemExit("Version 0.3.13 update failed")
gradle.write_text(g, encoding="utf-8")
main.write_text(s, encoding="utf-8")

# 5) Static guards.
check = main.read_text(encoding="utf-8")
for token in ("fields[i].setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_WORDS)",
              "ScrollView pricingScroll", "web.setWebViewClient(new WebViewClient()",
              "pageReady[0]=true", "web.createPrintDocumentAdapter"):
    if token not in check: raise SystemExit("Missing v0.3.13 guard: "+token)
if "addMoneyFormatter(prices[i]);" in check:
    raise SystemExit("Stable module price typing behavior changed")
print("Applied v0.3.13: explicit text owner field, scrollable module pricing, load-aware invoice preview/printing, stable pricing behavior.")
