@echo off
echo ========================================
echo  تنصيب المنصة الزراعية الذكية
echo ========================================
echo.

echo 📦 جاري تثبيت المتطلبات...
pip install flask flask-cors flask-bcrypt flask-jwt-extended

echo.
echo ✅ تم التثبيت بنجاح!
echo.
echo ========================================
echo  كيفية التشغيل:
echo  1. شغل server.py
echo  2. افتح index.html في المتصفح
echo ========================================
echo.
pause