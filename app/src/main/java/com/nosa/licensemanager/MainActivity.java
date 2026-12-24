package com.nosa.licensemanager;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import android.graphics.Typeface;
import android.graphics.Color;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import android.text.InputType;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

public class MainActivity extends Activity {
    private static final int RED = Color.rgb(198,40,40), GOLD = Color.rgb(194,139,0), INK = Color.rgb(32,36,43), MUTED = Color.rgb(105,113,125), BG = Color.rgb(245,246,248);
    private LinearLayout root, content, nav;
    private DB db;
    private String current = "خانه";

    @Override public void onCreate(Bundle state) { super.onCreate(state); getWindow().setStatusBarColor(BG); getWindow().setNavigationBarColor(Color.WHITE); getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR); db = new DB(); showPage("خانه"); }

    private int dp(float v) { return (int)(v * getResources().getDisplayMetrics().density + 0.5f); }
    private TextView text(String s, int size, int color, boolean bold) { TextView t = new TextView(this); t.setText(s); t.setTextSize(size); t.setTextColor(color); if (bold) t.setTypeface(Typeface.DEFAULT, Typeface.BOLD); t.setGravity(Gravity.RIGHT|Gravity.CENTER_VERTICAL); t.setTextDirection(View.TEXT_DIRECTION_RTL); return t; }
    private LinearLayout column() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); return l; }
    private LinearLayout row() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.HORIZONTAL); l.setGravity(Gravity.CENTER_VERTICAL); return l; }
    private void pad(View v, int h, int vert) { v.setPadding(dp(h),dp(vert),dp(h),dp(vert)); }
    private GradientDrawableBox bg(int color, int radius) { return new GradientDrawableBox(color, dp(radius)); }
    private static class GradientDrawableBox extends android.graphics.drawable.GradientDrawable { GradientDrawableBox(int c,int r){setColor(c);setCornerRadius(r);} }
    private LinearLayout.LayoutParams lp(int w,int h) { return new LinearLayout.LayoutParams(w<0?w:dp(w),h<0?h:dp(h)); }
    private void showPage(String page) {
        current=page; root=column(); root.setBackgroundColor(BG); setContentView(root);
        LinearLayout header=row(); pad(header,18,14); TextView brand=text("🛡  Nosa License Manager",18,RED,true); header.addView(brand,new LinearLayout.LayoutParams(0,dp(48),1)); TextView bell=text("●",18,GOLD,true); bell.setGravity(Gravity.CENTER); header.addView(bell,lp(34,48)); root.addView(header,lp(-1,64));
        ScrollView scroll=new ScrollView(this); content=column(); pad(content,18,8); scroll.addView(content); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        render(page);
        nav=row(); nav.setBackgroundColor(Color.WHITE); String[] tabs={"خانه","مشتریان","فروش","مجوزها","بیشتر"}; String[] icons={"⌂","♙","▣","◇","☰"};
        for(int i=0;i<tabs.length;i++){ final String p=tabs[i]; LinearLayout item=column(); item.setGravity(Gravity.CENTER); TextView ic=text(icons[i],21,p.equals(page)?RED:MUTED,true); ic.setGravity(Gravity.CENTER); TextView tx=text(p,11,p.equals(page)?RED:MUTED,p.equals(page)); tx.setGravity(Gravity.CENTER); item.addView(ic); item.addView(tx); item.setPadding(0,dp(7),0,dp(7)); item.setOnClickListener(v->showPage(p)); nav.addView(item,new LinearLayout.LayoutParams(0,dp(58),1)); }
        root.addView(nav,lp(-1,58));
    }
    private void title(String s,String sub){ content.addView(text(s,22,INK,true),lp(-1,42)); if(sub!=null) content.addView(text(sub,13,MUTED,false),lp(-1,28)); }
    private void card(View v){ v.setBackground(bg(Color.WHITE,18)); pad(v,15,13); LinearLayout.LayoutParams p=lp(-1,-2); p.bottomMargin=dp(10); content.addView(v,p); }
  private View metric(String label,String value,String icon,int color){
    LinearLayout c=column();
    TextView i=text(icon,22,color,true);
    c.addView(i);
    c.addView(text(value,27,INK,true));
    c.addView(text(label,12,MUTED,false));
    c.setBackground(bg(Color.WHITE,18));
    pad(c,15,13);
    return c;
}
    private void action(String label,String icon,Runnable run){ TextView b=text(icon+"   "+label,15,RED,true); b.setBackground(bg(Color.WHITE,14)); pad(b,14,15); b.setOnClickListener(v->run.run()); LinearLayout.LayoutParams p=lp(-1,-2); p.bottomMargin=dp(9); content.addView(b,p); }
    private void render(String page){
        if(page.equals("خانه")){ title("سلام، خوش آمدید","مدیریت فروش و مجوزها"); LinearLayout grid=row(); grid.setGravity(Gravity.TOP); LinearLayout left=column(),right=column(); grid.addView(right,new LinearLayout.LayoutParams(0,-2,1)); grid.addView(left,new LinearLayout.LayoutParams(0,-2,1)); right.addView(metric("کل مشتریان",db.count("customers"),"♙",RED)); left.addView(metric("محصولات",db.count("products"),"▣",GOLD)); right.addView(metric("فاکتورهای ثبت‌شده",db.count("sales"),"▤",GOLD)); left.addView(metric("درخواست‌های آزمایشی",db.count("requests"),"◇",RED)); content.addView(grid); title("دسترسی سریع",null); action("ثبت مشتری","＋",()->customerForm()); action("ثبت فروش آزمایشی","＋",()->showPage("فروش")); action("مدیریت محصولات","▣",()->showPage("بیشتر")); action("درخواست مجوز آزمایشی","◇",()->showPage("مجوزها")); }
        else if(page.equals("مشتریان")){ title("مشتریان","اطلاعات مشتریان روی همین گوشی ذخیره می‌شود."); action("افزودن مشتری جدید","＋",()->customerForm()); Cursor c=db.getReadableDatabase().rawQuery("SELECT name,phone,email,address FROM customers ORDER BY id DESC",null); if(c.getCount()==0) empty("هنوز مشتری ثبت نشده است."); while(c.moveToNext()){ LinearLayout box=column(); box.addView(text(c.getString(0),16,INK,true)); box.addView(text(c.getString(1),13,MUTED,false)); if(c.getString(2)!=null&&!c.getString(2).isEmpty())box.addView(text(c.getString(2),12,MUTED,false)); if(c.getString(3)!=null&&!c.getString(3).isEmpty())box.addView(text(c.getString(3),12,MUTED,false)); card(box);} c.close(); }
        else if(page.equals("فروش")){ title("فروش و فاکتورها","نسخه آزمایشی آفلاین"); action("ثبت فروش آزمایشی","＋",()->saleForm()); Cursor c=db.getReadableDatabase().rawQuery("SELECT customer,product,amount,created FROM sales ORDER BY id DESC",null); if(c.getCount()==0)empty("هنوز فروشی ثبت نشده است."); while(c.moveToNext()){LinearLayout b=column();b.addView(text(c.getString(0)+" — "+c.getString(1),15,INK,true));b.addView(text(c.getString(2)+" تومان",14,RED,true));b.addView(text(c.getString(3),11,MUTED,false));card(b);}c.close(); }
        else if(page.equals("مجوزها")){ title("مدیریت مجوزها","محیط آزمایشی؛ صدور واقعی هنوز فعال نیست."); action("ثبت درخواست آزمایشی","＋",()->requestForm()); Cursor c=db.getReadableDatabase().rawQuery("SELECT customer,product,device,status FROM requests ORDER BY id DESC",null); if(c.getCount()==0)empty("درخواستی ثبت نشده است."); while(c.moveToNext()){LinearLayout b=column();b.addView(text(c.getString(0)+" — "+c.getString(1),15,INK,true));b.addView(text("سیستم: "+c.getString(2),12,MUTED,false));b.addView(text(c.getString(3),12,GOLD,true));card(b);}c.close(); }
        else { title("بیشتر","امکانات نسخه‌های بعدی"); action("مدیریت محصولات و قیمت‌ها","▣",()->productForm()); action("گزارش مالی","▤",()->new AlertDialog.Builder(this).setMessage("گزارش مالی در نسخه بعدی تکمیل می‌شود.").setPositiveButton("باشه",null).show()); action("پشتیبان‌گیری و بازیابی","◈",()->new AlertDialog.Builder(this).setMessage("پشتیبان‌گیری رمزگذاری‌شده در مرحله بعد اضافه می‌شود.").setPositiveButton("باشه",null).show()); action("تنظیمات فروشنده","⚙",()->new AlertDialog.Builder(this).setMessage("تنظیمات فروشنده در نسخه بعدی تکمیل می‌شود.").setPositiveButton("باشه",null).show()); }
    }
    private void empty(String s){ TextView t=text(s,13,MUTED,false); t.setGravity(Gravity.CENTER); t.setBackground(bg(Color.WHITE,16)); pad(t,12,22); content.addView(t,lp(-1,-2)); }
    private EditText field(String hint,int type){ EditText e=new EditText(this);e.setSingleLine(true);e.setHint(hint);e.setTextSize(14);e.setInputType(type);e.setTextDirection(View.TEXT_DIRECTION_FIRST_STRONG);e.setGravity(Gravity.RIGHT|Gravity.CENTER_VERTICAL);e.setPadding(dp(12),0,dp(12),0);e.setBackground(bg(BG,12));LinearLayout.LayoutParams p=lp(-1,52);p.bottomMargin=dp(9);return e; }
    private void dialog(String title, EditText[] fields, String[] keys, java.util.function.Consumer<String[]> save){ LinearLayout box=column();pad(box,18,10);for(EditText e:fields)box.addView(e,lp(-1,52));new AlertDialog.Builder(this).setTitle(title).setView(box).setNegativeButton("انصراف",null).setPositiveButton("ذخیره",(d,w)->{String[] vals=new String[fields.length];for(int i=0;i<fields.length;i++)vals[i]=fields[i].getText().toString().trim();save.accept(vals);showPage(current);}).show(); }
    private void customerForm(){EditText n=field("نام مشتری / شرکت *",InputType.TYPE_CLASS_TEXT),p=field("شماره تلفن *",InputType.TYPE_CLASS_PHONE),e=field("ایمیل (اختیاری)",InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS),a=field("آدرس (اختیاری)",InputType.TYPE_CLASS_TEXT);dialog("ثبت مشتری",new EditText[]{n,p,e,a},null,v->{if(v[0].isEmpty()||v[1].isEmpty()){toast("نام و شماره تلفن الزامی است.");return;}ContentValues x=new ContentValues();x.put("name",v[0]);x.put("phone",v[1]);x.put("email",v[2]);x.put("address",v[3]);db.getWritableDatabase().insert("customers",null,x);toast("مشتری ذخیره شد.");});}
    private void productForm(){EditText n=field("نام محصول",InputType.TYPE_CLASS_TEXT),p=field("قیمت پایه (تومان)",InputType.TYPE_CLASS_NUMBER);dialog("افزودن محصول",new EditText[]{n,p},null,v->{if(v[0].isEmpty())return;ContentValues x=new ContentValues();x.put("name",v[0]);x.put("price",v[1]);db.getWritableDatabase().insert("products",null,x);toast("محصول ذخیره شد.");});}
    private void saleForm(){String[] customers=db.names("customers"),products=db.names("products");if(customers.length==0||products.length==0){new AlertDialog.Builder(this).setMessage("ابتدا حداقل یک مشتری و یک محصول ثبت کن.").setPositiveButton("باشه",null).show();return;}EditText c=field("نام مشتری: "+customers[0],InputType.TYPE_CLASS_TEXT),p=field("نام محصول: "+products[0],InputType.TYPE_CLASS_TEXT),a=field("مبلغ نهایی (تومان)",InputType.TYPE_CLASS_NUMBER);dialog("ثبت فروش آزمایشی",new EditText[]{c,p,a},null,v->{ContentValues x=new ContentValues();x.put("customer",v[0].isEmpty()?customers[0]:v[0]);x.put("product",v[1].isEmpty()?products[0]:v[1]);x.put("amount",v[2]);x.put("created",new SimpleDateFormat("yyyy/MM/dd",Locale.getDefault()).format(new Date()));db.getWritableDatabase().insert("sales",null,x);toast("فروش آزمایشی ثبت شد.");});}
    private void requestForm(){EditText c=field("نام مشتری",InputType.TYPE_CLASS_TEXT),p=field("نام محصول",InputType.TYPE_CLASS_TEXT),d=field("شناسه / نام سیستم",InputType.TYPE_CLASS_TEXT);dialog("درخواست مجوز آزمایشی",new EditText[]{c,p,d},null,v->{ContentValues x=new ContentValues();x.put("customer",v[0]);x.put("product",v[1]);x.put("device",v[2]);x.put("status","در انتظار بررسی — آزمایشی");db.getWritableDatabase().insert("requests",null,x);toast("درخواست آزمایشی ثبت شد.");});}
    private void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
    private class DB extends SQLiteOpenHelper { DB(){super(MainActivity.this,"nosa_license_manager.db",null,1);} public void onCreate(SQLiteDatabase d){d.execSQL("CREATE TABLE customers(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,phone TEXT NOT NULL,email TEXT,address TEXT)");d.execSQL("CREATE TABLE products(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,price TEXT)");d.execSQL("CREATE TABLE sales(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT,product TEXT,amount TEXT,created TEXT)");d.execSQL("CREATE TABLE requests(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT,product TEXT,device TEXT,status TEXT)");} public void onUpgrade(SQLiteDatabase d,int o,int n){} String count(String table){Cursor c=getReadableDatabase().rawQuery("SELECT COUNT(*) FROM "+table,null);c.moveToFirst();String s=c.getString(0);c.close();return s;} String[] names(String table){Cursor c=getReadableDatabase().rawQuery("SELECT name FROM "+table+" ORDER BY id DESC",null);String[] a=new String[c.getCount()];int i=0;while(c.moveToNext())a[i++]=c.getString(0);c.close();return a;} }
}
