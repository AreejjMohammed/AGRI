from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
from datetime import datetime, timedelta
import hashlib
import json
import os
import math
from functools import wraps
import random

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app, resources={r"/*": {"origins": "*"}})

# ========== التهيئة ==========
def init_db():
    print("🔧 جاري إنشاء قاعدة البيانات المتكاملة...")
    
    conn = sqlite3.connect('agriculture.db', check_same_thread=False)
    cursor = conn.cursor()
    
    # جدول المستخدمين
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            email TEXT,
            password TEXT NOT NULL,
            user_type TEXT DEFAULT 'farmer',
            governorate TEXT,
            farm_size REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # جدول السيناريوهات الزراعية
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scenarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            crop_type TEXT NOT NULL,
            land_area REAL NOT NULL,
            soil_type TEXT,
            irrigation_method TEXT,
            seed_cost_per_feddan REAL DEFAULT 0,
            fertilizer_cost_per_feddan REAL DEFAULT 0,
            water_cost_per_feddan REAL DEFAULT 0,
            labor_cost_per_feddan REAL DEFAULT 0,
            other_costs_per_feddan REAL DEFAULT 0,
            planting_date DATE,
            total_cost REAL DEFAULT 0,
            expected_yield REAL DEFAULT 0,
            risk_score REAL DEFAULT 0,
            risk_level TEXT,
            expected_price_per_ton REAL DEFAULT 0,
            expected_revenue REAL DEFAULT 0,
            expected_profit REAL DEFAULT 0,
            analysis_data TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # جدول التحليل الجوي
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS weather_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            governorate TEXT NOT NULL,
            city TEXT NOT NULL,
            crop_type TEXT NOT NULL,
            temperature REAL,
            humidity REAL,
            rain_chance REAL,
            wind_speed REAL,
            pressure REAL,
            condition TEXT,
            forecast_period TEXT,
            season TEXT,
            irrigation_level TEXT,
            advice TEXT,
            alerts TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # جدول التنبيهات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            scenario_id INTEGER,
            type TEXT NOT NULL,
            message TEXT NOT NULL,
            priority TEXT DEFAULT 'medium',
            is_read BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (scenario_id) REFERENCES scenarios (id) ON DELETE CASCADE
        )
    ''')
    
    # جدول المقارنات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS comparisons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            scenario1_id INTEGER NOT NULL,
            scenario2_id INTEGER NOT NULL,
            comparison_data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (scenario1_id) REFERENCES scenarios (id) ON DELETE CASCADE,
            FOREIGN KEY (scenario2_id) REFERENCES scenarios (id) ON DELETE CASCADE
        )
    ''')
    
    # جدول بيانات السوق
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS market_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crop_type TEXT NOT NULL,
            price REAL NOT NULL,
            change_percent REAL,
            unit TEXT,
            region TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # جدول البيانات الجوية
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS weather_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            governorate TEXT NOT NULL,
            city TEXT NOT NULL,
            temperature REAL,
            humidity REAL,
            condition TEXT,
            rain_chance REAL,
            wind_speed REAL,
            pressure REAL,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    
    # إضافة بيانات أولية إذا كانت الجداول فارغة
    init_sample_data(cursor)
    
    conn.close()
    print("✅ قاعدة البيانات جاهزة بتصميم متكامل!")

def init_sample_data(cursor):
    """إضافة بيانات أولية للبرنامج"""
    
    # التحقق مما إذا كانت الجداول فارغة
    cursor.execute("SELECT COUNT(*) FROM market_data")
    if cursor.fetchone()[0] == 0:
        print("📊 إضافة بيانات المحاصيل والأسعار...")
        crop_prices = [
            ('قمح', 8000, 2.5, 'طن'),
            ('ذرة', 6000, 3.0, 'طن'),
            ('أرز', 7000, 4.0, 'طن'),
            ('قطن', 15000, 2.0, 'قنطار'),
            ('بطاطس', 3000, 10.0, 'طن'),
            ('طماطم', 2000, 20.0, 'طن'),
            ('بصل', 2500, 15.0, 'طن'),
            ('ثوم', 12000, 8.0, 'طن'),
            ('فول', 9000, 2.0, 'طن'),
            ('عدس', 15000, 1.5, 'طن'),
            ('برسيم', 1500, 25.0, 'طن'),
            ('موالح', 5000, 15.0, 'طن'),
            ('عنب', 8000, 8.0, 'طن'),
            ('تمور', 10000, 10.0, 'طن'),
            ('زيتون', 12000, 6.0, 'طن'),
            ('قصب السكر', 2000, 30.0, 'طن'),
            ('فلفل', 6000, 10.0, 'طن'),
            ('باذنجان', 3000, 12.0, 'طن'),
            ('خيار', 2500, 15.0, 'طن'),
            ('كوسة', 2000, 12.0, 'طن'),
            ('بامية', 3000, 8.0, 'طن'),
            ('ملوخية', 4000, 5.0, 'طن'),
            ('سمسم', 18000, 1.0, 'طن'),
            ('فول سوداني', 12000, 2.5, 'طن')
        ]
        
        for crop, price, yield_per_feddan, unit in crop_prices:
            cursor.execute('''
                INSERT INTO market_data (crop_type, price, change_percent, unit)
                VALUES (?, ?, ?, ?)
            ''', (crop, price, 0.0, unit))
    
    cursor.execute("SELECT COUNT(*) FROM weather_data")
    if cursor.fetchone()[0] == 0:
        print("🌤️ إضافة بيانات الطقس...")
        weather_data = [
            ('القاهرة', 'وسط البلد', 28, 40, 'مشمس', 5, 15, 1013),
            ('الإسكندرية', 'المتنزه', 25, 65, 'غائم جزئياً', 20, 20, 1010),
            ('الجيزة', 'مدينة الجيزة', 29, 35, 'مشمس', 5, 12, 1012),
            ('الأقصر', 'مدينة الأقصر', 35, 20, 'مشمس', 0, 10, 1008),
            ('أسوان', 'مدينة أسوان', 38, 15, 'مشمس', 0, 8, 1005),
            ('البحيرة', 'دمنهور', 27, 50, 'غائم', 10, 18, 1011),
            ('الغربية', 'طنطا', 26, 55, 'غائم جزئياً', 15, 14, 1010),
            ('المنيا', 'المنيا', 32, 30, 'مشمس', 0, 12, 1009),
            ('سوهاج', 'سوهاج', 34, 25, 'مشمس', 0, 10, 1007),
            ('قنا', 'قنا', 36, 22, 'مشمس', 0, 9, 1006)
        ]
        
        for governorate, city, temp, humidity, condition, rain, wind, pressure in weather_data:
            cursor.execute('''
                INSERT INTO weather_data 
                (governorate, city, temperature, humidity, condition, rain_chance, wind_speed, pressure)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (governorate, city, temp, humidity, condition, rain, wind, pressure))

# ========== دوال المساعدة ==========
def hash_password(password):
    """تشفير كلمة المرور"""
    return hashlib.sha256(password.encode()).hexdigest()

def check_password(hashed_password, user_password):
    """التحقق من كلمة المرور"""
    return hashed_password == hash_password(user_password)

def validate_token(token):
    """التحقق من صحة التوكن"""
    if not token or not token.startswith('user_'):
        return None
    
    try:
        parts = token.split('_')
        if len(parts) != 3:
            return None
        
        user_id = int(parts[1])
        timestamp = float(parts[2])
        
        # التحقق من انتهاء صلاحية التوكن (24 ساعة)
        if datetime.now().timestamp() - timestamp > 86400:
            return None
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()
        
        return user_id if user else None
    except:
        return None

def get_db_connection():
    """إنشاء اتصال بقاعدة البيانات"""
    conn = sqlite3.connect('agriculture.db', check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

# ========== Middleware ==========
def token_required(f):
    """ديكوراتور للتحقق من التوكن"""
    @wraps(f)
    def decorated(*args, **kwargs):
        # السماح بطرق OPTIONS للـ CORS
        if request.method == 'OPTIONS':
            return jsonify({'status': 'success'}), 200
            
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        
        # السماح ببعض الـ endpoints بدون توكن
        if request.endpoint in ['login', 'register', 'test', 'system_status', 
                               'get_governorates', 'get_cities', 'get_current_weather',
                               'get_weather_forecast', 'get_market_prices', 'get_crops_info']:
            return f(*args, **kwargs)
        
        user_id = validate_token(token)
        if not user_id:
            return jsonify({'error': 'توكن غير صالح أو منتهي الصلاحية'}), 401
        
        request.user_id = user_id
        return f(*args, **kwargs)
    return decorated

# ========== APIs للمصادقة ==========
@app.route('/api/register', methods=['POST', 'OPTIONS'])
def register():
    """تسجيل مستخدم جديد"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        # الحصول على البيانات
        if not request.is_json:
            return jsonify({'error': 'البيانات يجب أن تكون JSON'}), 400
            
        data = request.get_json()
        
        # التحقق من البيانات المطلوبة
        required_fields = ['name', 'email', 'password']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            return jsonify({'error': f'الحقول المطلوبة: {", ".join(missing_fields)}'}), 400
        
        name = data['name'].strip()
        email = data['email'].strip().lower()
        password = data['password'].strip()
        
        # بيانات إضافية
        phone = data.get('phone', '').strip()
        user_type = data.get('user_type', 'farmer')
        governorate = data.get('governorate')
        farm_size = data.get('farmSize')
        
        # التحقق من صحة البيانات
        if len(password) < 4:
            return jsonify({'error': 'كلمة المرور يجب أن تكون 4 أحرف على الأقل'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # التحقق من عدم وجود بريد إلكتروني مكرر
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        if cursor.fetchone():
            conn.close()
            return jsonify({'error': 'البريد الإلكتروني مسجل بالفعل'}), 400
        
        # التحقق من عدم وجود رقم هاتف مكرر (إذا كان موجوداً)
        if phone:
            cursor.execute('SELECT * FROM users WHERE phone = ?', (phone,))
            if cursor.fetchone():
                conn.close()
                return jsonify({'error': 'رقم الهاتف مسجل بالفعل'}), 400
        
        # تشفير كلمة المرور
        hashed_password = hash_password(password)
        
        # إدخال المستخدم الجديد
        cursor.execute('''
            INSERT INTO users (name, phone, email, password, user_type, governorate, farm_size)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (name, phone, email, hashed_password, user_type, governorate, farm_size))
        
        conn.commit()
        user_id = cursor.lastrowid
        
        # إنشاء توكن
        token = f"user_{user_id}_{datetime.now().timestamp()}"
        
        # الحصول على بيانات المستخدم
        cursor.execute('SELECT id, name, phone, email, user_type, governorate, farm_size FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        
        conn.close()
        
        return jsonify({
            'message': 'تم التسجيل بنجاح',
            'access_token': token,
            'user': {
                'id': user['id'],
                'name': user['name'],
                'phone': user['phone'],
                'email': user['email'],
                'user_type': user['user_type'],
                'governorate': user['governorate'],
                'farmSize': user['farm_size']
            }
        }), 201
        
    except Exception as e:
        return jsonify({'error': f'خطأ في التسجيل: {str(e)}'}), 500

@app.route('/api/login', methods=['POST', 'OPTIONS'])
def login():
    """تسجيل دخول المستخدم"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        if not request.is_json:
            return jsonify({'error': 'البيانات يجب أن تكون JSON'}), 400
            
        data = request.get_json()
        
        if not data or 'email' not in data or 'password' not in data:
            return jsonify({'error': 'الرجاء إدخال البريد الإلكتروني وكلمة المرور'}), 400
        
        email = data['email'].strip().lower()
        password = data['password'].strip()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # البحث بالموديل الجديد (email)
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        
        # إذا لم يتم العثور بالبريد، جرب بالهاتف
        if not user and email.isdigit():
            cursor.execute('SELECT * FROM users WHERE phone = ?', (email,))
            user = cursor.fetchone()
        
        conn.close()
        
        if not user:
            return jsonify({'error': 'البريد الإلكتروني أو كلمة المرور غير صحيحة'}), 401
        
        if not check_password(user['password'], password):
            return jsonify({'error': 'البريد الإلكتروني أو كلمة المرور غير صحيحة'}), 401
        
        # إنشاء توكن جديد
        token = f"user_{user['id']}_{datetime.now().timestamp()}"
        
        return jsonify({
            'message': 'تم تسجيل الدخول بنجاح',
            'access_token': token,
            'user': {
                'id': user['id'],
                'name': user['name'],
                'phone': user['phone'],
                'email': user['email'],
                'user_type': user['user_type'],
                'governorate': user['governorate'],
                'farmSize': user['farm_size']
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في تسجيل الدخول: {str(e)}'}), 500

@app.route('/api/profile', methods=['GET'])
@token_required
def get_profile():
    """الحصول على بيانات الملف الشخصي"""
    try:
        user_id = request.user_id
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, phone, email, user_type, governorate, farm_size, created_at 
            FROM users WHERE id = ?
        ''', (user_id,))
        
        user = cursor.fetchone()
        conn.close()
        
        if not user:
            return jsonify({'error': 'المستخدم غير موجود'}), 404
        
        return jsonify({
            'user': {
                'id': user['id'],
                'name': user['name'],
                'phone': user['phone'],
                'email': user['email'],
                'user_type': user['user_type'],
                'governorate': user['governorate'],
                'farmSize': user['farm_size'],
                'createdAt': user['created_at']
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في الحصول على الملف الشخصي: {str(e)}'}), 500

@app.route('/api/profile', methods=['PUT'])
@token_required
def update_profile():
    """تحديث الملف الشخصي"""
    try:
        user_id = request.user_id
        
        if not request.is_json:
            return jsonify({'error': 'البيانات يجب أن تكون JSON'}), 400
            
        data = request.get_json()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # التحقق من وجود المستخدم
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        
        if not user:
            conn.close()
            return jsonify({'error': 'المستخدم غير موجود'}), 404
        
        # تحديث البيانات
        updates = []
        values = []
        
        if 'name' in data:
            updates.append('name = ?')
            values.append(data['name'].strip())
        
        if 'phone' in data:
            # التحقق من عدم تكرار الرقم
            phone = data['phone'].strip()
            cursor.execute('SELECT id FROM users WHERE phone = ? AND id != ?', (phone, user_id))
            if cursor.fetchone():
                conn.close()
                return jsonify({'error': 'رقم الهاتف مسجل بالفعل'}), 400
            updates.append('phone = ?')
            values.append(phone)
        
        if 'governorate' in data:
            updates.append('governorate = ?')
            values.append(data['governorate'])
        
        if 'farmSize' in data:
            try:
                farm_size = float(data['farmSize'])
                updates.append('farm_size = ?')
                values.append(farm_size)
            except ValueError:
                conn.close()
                return jsonify({'error': 'قيمة حقل المزرعة غير صحيحة'}), 400
        
        # تطبيق التحديثات إذا كانت موجودة
        if updates:
            values.append(user_id)
            query = f'UPDATE users SET {", ".join(updates)} WHERE id = ?'
            cursor.execute(query, values)
            conn.commit()
        
        # جلب البيانات المحدثة
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        updated_user = cursor.fetchone()
        
        conn.close()
        
        return jsonify({
            'message': 'تم تحديث الملف الشخصي بنجاح',
            'user': {
                'id': updated_user['id'],
                'name': updated_user['name'],
                'phone': updated_user['phone'],
                'email': updated_user['email'],
                'user_type': updated_user['user_type'],
                'governorate': updated_user['governorate'],
                'farmSize': updated_user['farm_size']
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في تحديث الملف الشخصي: {str(e)}'}), 500

# ========== APIs للسيناريوهات الزراعية ==========
@app.route('/api/scenarios', methods=['POST', 'OPTIONS'])
@token_required
def create_scenario():
    """إنشاء سيناريو زراعي جديد"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        user_id = request.user_id
        
        if not request.is_json:
            return jsonify({'error': 'البيانات يجب أن تكون JSON'}), 400
            
        data = request.get_json()
        
        # التحقق من البيانات المطلوبة
        required_fields = ['crop_type', 'land_area']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            return jsonify({'error': f'الحقول المطلوبة: {", ".join(missing_fields)}'}), 400
        
        try:
            land_area = float(data['land_area'])
            seed_cost = float(data.get('seed_cost_per_feddan', 500))
            fertilizer_cost = float(data.get('fertilizer_cost_per_feddan', 800))
            water_cost = float(data.get('water_cost_per_feddan', 300))
            labor_cost = float(data.get('labor_cost_per_feddan', 1000))
            other_costs = float(data.get('other_costs_per_feddan', 200))
        except ValueError:
            return jsonify({'error': 'القيم الرقمية غير صحيحة'}), 400
        
        # اسم السيناريو
        scenario_name = data.get('name', f'زراعة {data["crop_type"]}')
        
        # بيانات إضافية
        soil_type = data.get('soil_type', 'طينية')
        irrigation_method = data.get('irrigation_method', 'تنقيط')
        planting_date = data.get('planting_date')
        region = data.get('region')
        notes = data.get('notes')
        
        # حساب التكاليف
        cost_per_feddan = seed_cost + fertilizer_cost + water_cost + labor_cost + other_costs
        total_cost = cost_per_feddan * land_area
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO scenarios 
            (user_id, name, crop_type, land_area, soil_type, irrigation_method,
             seed_cost_per_feddan, fertilizer_cost_per_feddan, water_cost_per_feddan,
             labor_cost_per_feddan, other_costs_per_feddan, planting_date, total_cost)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id,
            scenario_name,
            data['crop_type'],
            land_area,
            soil_type,
            irrigation_method,
            seed_cost,
            fertilizer_cost,
            water_cost,
            labor_cost,
            other_costs,
            planting_date,
            total_cost
        ))
        
        conn.commit()
        scenario_id = cursor.lastrowid
        
        conn.close()
        
        return jsonify({
            'message': 'تم إنشاء السيناريو بنجاح',
            'scenario_id': scenario_id,
            'total_cost': total_cost,
            'cost_per_feddan': cost_per_feddan
        }), 201
        
    except Exception as e:
        return jsonify({'error': f'خطأ في إنشاء السيناريو: {str(e)}'}), 500

@app.route('/api/scenarios', methods=['GET'])
@token_required
def get_scenarios():
    """الحصول على جميع سيناريوهات المستخدم"""
    try:
        user_id = request.user_id
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, crop_type, land_area, soil_type, irrigation_method,
                   total_cost, expected_yield, risk_score, risk_level,
                   expected_price_per_ton, expected_revenue, expected_profit,
                   planting_date, created_at, analysis_data
            FROM scenarios 
            WHERE user_id = ? 
            ORDER BY created_at DESC
        ''', (user_id,))
        
        scenarios = cursor.fetchall()
        conn.close()
        
        scenarios_list = []
        for scenario in scenarios:
            scenario_dict = dict(scenario)
            if scenario_dict['analysis_data']:
                try:
                    scenario_dict['analysis_data'] = json.loads(scenario_dict['analysis_data'])
                except:
                    scenario_dict['analysis_data'] = None
            
            scenarios_list.append(scenario_dict)
        
        return jsonify({
            'scenarios': scenarios_list,
            'count': len(scenarios_list)
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في الحصول على السيناريوهات: {str(e)}'}), 500

@app.route('/api/scenarios/<int:scenario_id>', methods=['GET'])
@token_required
def get_scenario(scenario_id):
    """الحصول على سيناريو محدد"""
    try:
        user_id = request.user_id
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM scenarios 
            WHERE id = ? AND user_id = ?
        ''', (scenario_id, user_id))
        
        scenario = cursor.fetchone()
        conn.close()
        
        if not scenario:
            return jsonify({'error': 'السيناريو غير موجود'}), 404
        
        scenario_dict = dict(scenario)
        if scenario_dict['analysis_data']:
            try:
                scenario_dict['analysis_data'] = json.loads(scenario_dict['analysis_data'])
            except:
                scenario_dict['analysis_data'] = None
        
        return jsonify({
            'scenario': scenario_dict
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في الحصول على السيناريو: {str(e)}'}), 500

@app.route('/api/scenarios/<int:scenario_id>', methods=['DELETE'])
@token_required
def delete_scenario(scenario_id):
    """حذف سيناريو"""
    try:
        user_id = request.user_id
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # التحقق من ملكية السيناريو
        cursor.execute('SELECT * FROM scenarios WHERE id = ? AND user_id = ?', (scenario_id, user_id))
        scenario = cursor.fetchone()
        
        if not scenario:
            conn.close()
            return jsonify({'error': 'السيناريو غير موجود'}), 404
        
        cursor.execute('DELETE FROM scenarios WHERE id = ?', (scenario_id,))
        conn.commit()
        conn.close()
        
        return jsonify({
            'message': 'تم حذف السيناريو بنجاح'
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في حذف السيناريو: {str(e)}'}), 500

@app.route('/api/scenarios/<int:scenario_id>', methods=['PUT'])
@token_required
def update_scenario(scenario_id):
    """تحديث سيناريو"""
    try:
        user_id = request.user_id
        
        if not request.is_json:
            return jsonify({'error': 'البيانات يجب أن تكون JSON'}), 400
            
        data = request.get_json()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # التحقق من ملكية السيناريو
        cursor.execute('SELECT * FROM scenarios WHERE id = ? AND user_id = ?', (scenario_id, user_id))
        scenario = cursor.fetchone()
        
        if not scenario:
            conn.close()
            return jsonify({'error': 'السيناريو غير موجود'}), 404
        
        # تجهيز البيانات للتحديث
        updates = []
        values = []
        
        if 'name' in data:
            updates.append('name = ?')
            values.append(data['name'].strip())
        
        if 'crop_type' in data:
            updates.append('crop_type = ?')
            values.append(data['crop_type'])
        
        if 'land_area' in data:
            try:
                land_area = float(data['land_area'])
                updates.append('land_area = ?')
                values.append(land_area)
            except ValueError:
                conn.close()
                return jsonify({'error': 'مساحة الأرض غير صحيحة'}), 400
        
        if 'soil_type' in data:
            updates.append('soil_type = ?')
            values.append(data['soil_type'])
        
        if 'irrigation_method' in data:
            updates.append('irrigation_method = ?')
            values.append(data['irrigation_method'])
        
        if 'planting_date' in data:
            updates.append('planting_date = ?')
            values.append(data['planting_date'])
        
        # تحديث التكاليف إذا تم توفيرها
        cost_fields = {
            'seed_cost_per_feddan': 'seed_cost_per_feddan',
            'fertilizer_cost_per_feddan': 'fertilizer_cost_per_feddan',
            'water_cost_per_feddan': 'water_cost_per_feddan',
            'labor_cost_per_feddan': 'labor_cost_per_feddan',
            'other_costs_per_feddan': 'other_costs_per_feddan'
        }
        
        for field, column in cost_fields.items():
            if field in data:
                try:
                    value = float(data[field])
                    updates.append(f'{column} = ?')
                    values.append(value)
                except ValueError:
                    conn.close()
                    return jsonify({'error': f'قيمة {field} غير صحيحة'}), 400
        
        # إعادة حساب التكلفة الإجمالية إذا تم تحديث أي تكلفة
        if any(field in data for field in cost_fields.keys()) or 'land_area' in data:
            # جلب التكاليف الحالية أو الجديدة
            seed = float(data.get('seed_cost_per_feddan', scenario['seed_cost_per_feddan']))
            fertilizer = float(data.get('fertilizer_cost_per_feddan', scenario['fertilizer_cost_per_feddan']))
            water = float(data.get('water_cost_per_feddan', scenario['water_cost_per_feddan']))
            labor = float(data.get('labor_cost_per_feddan', scenario['labor_cost_per_feddan']))
            other = float(data.get('other_costs_per_feddan', scenario['other_costs_per_feddan']))
            land = float(data.get('land_area', scenario['land_area']))
            
            total_cost = (seed + fertilizer + water + labor + other) * land
            updates.append('total_cost = ?')
            values.append(total_cost)
        
        # تطبيق التحديثات
        if updates:
            values.append(scenario_id)
            values.append(user_id)
            query = f'UPDATE scenarios SET {", ".join(updates)} WHERE id = ? AND user_id = ?'
            cursor.execute(query, values)
            conn.commit()
        
        # جلب البيانات المحدثة
        cursor.execute('SELECT * FROM scenarios WHERE id = ? AND user_id = ?', (scenario_id, user_id))
        updated_scenario = cursor.fetchone()
        
        conn.close()
        
        return jsonify({
            'message': 'تم تحديث السيناريو بنجاح',
            'scenario': dict(updated_scenario)
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في تحديث السيناريو: {str(e)}'}), 500

# ========== APIs للتحليل ==========
@app.route('/api/analyze', methods=['POST', 'OPTIONS'])
@token_required
def analyze_scenario():
    """تحليل سيناريو زراعي متقدم"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        user_id = request.user_id
        
        if not request.is_json:
            return jsonify({'error': 'البيانات يجب أن تكون JSON'}), 400
            
        data = request.get_json()
        
        if not data or 'scenario_id' not in data:
            return jsonify({'error': 'معرف السيناريو مطلوب'}), 400
        
        scenario_id = data['scenario_id']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            'SELECT * FROM scenarios WHERE id = ? AND user_id = ?',
            (scenario_id, user_id)
        )
        scenario = cursor.fetchone()
        
        if not scenario:
            conn.close()
            return jsonify({'error': 'السيناريو غير موجود'}), 404
        
        # بيانات المحاصيل المفصلة
        crop_data = {
            'قمح': {
                'yield': 2.5, 'price': 8000, 
                'water_needs': 'متوسطة', 'risk': 30,
                'season': 'شتوي', 'duration': '180 يوم',
                'fertilizer_needs': 'عالي', 'pests': ['صدأ الأوراق', 'السوس']
            },
            'ذرة': {
                'yield': 3.0, 'price': 6000,
                'water_needs': 'عالية', 'risk': 40,
                'season': 'صيفي', 'duration': '120 يوم',
                'fertilizer_needs': 'متوسط', 'pests': ['دودة الذرة', 'الحفار']
            },
            'أرز': {
                'yield': 4.0, 'price': 7000,
                'water_needs': 'عالية جداً', 'risk': 50,
                'season': 'صيفي', 'duration': '150 يوم',
                'fertilizer_needs': 'عالي', 'pests': ['ندوة الأرز', 'الحشرة القشرية']
            },
            'قطن': {
                'yield': 2.0, 'price': 15000,
                'water_needs': 'عالية', 'risk': 45,
                'season': 'صيفي', 'duration': '200 يوم',
                'fertilizer_needs': 'متوسط', 'pests': ['دودة اللوز', 'العنكبوت الأحمر']
            },
            'بطاطس': {
                'yield': 10.0, 'price': 3000,
                'water_needs': 'متوسطة', 'risk': 35,
                'season': 'شتوي', 'duration': '120 يوم',
                'fertilizer_needs': 'عالي', 'pests': ['الندوة المتأخرة', 'حفار ساق البطاطس']
            },
            'طماطم': {
                'yield': 20.0, 'price': 2000,
                'water_needs': 'متوسطة', 'risk': 40,
                'season': 'متعدد', 'duration': '90 يوم',
                'fertilizer_needs': 'متوسط', 'pests': ['ذبابة الفاكهة', 'البياض الدقيقي']
            },
            'بصل': {
                'yield': 15.0, 'price': 2500,
                'water_needs': 'منخفضة', 'risk': 25,
                'season': 'شتوي', 'duration': '120 يوم',
                'fertilizer_needs': 'متوسط', 'pests': ['ذبابة البصل', 'التعفن']
            },
            'ثوم': {
                'yield': 8.0, 'price': 12000,
                'water_needs': 'منخفضة', 'risk': 30,
                'season': 'شتوي', 'duration': '150 يوم',
                'fertilizer_needs': 'متوسط', 'pests': ['سوس الثوم', 'الصدأ']
            },
            'فول': {
                'yield': 2.0, 'price': 9000,
                'water_needs': 'منخفضة', 'risk': 20,
                'season': 'شتوي', 'duration': '100 يوم',
                'fertilizer_needs': 'منخفض', 'pests': ['حشرة الفول', 'البياض الزغبي']
            },
            'عدس': {
                'yield': 1.5, 'price': 15000,
                'water_needs': 'منخفضة', 'risk': 25,
                'season': 'شتوي', 'duration': '110 يوم',
                'fertilizer_needs': 'منخفض', 'pests': ['سوس العدس', 'الأصداء']
            },
            'برسيم': {
                'yield': 25.0, 'price': 1500,
                'water_needs': 'عالية', 'risk': 35,
                'season': 'متعدد', 'duration': '30 يوم',
                'fertilizer_needs': 'عالي', 'pests': ['حشرة البرسيم', 'البياض الدقيقي']
            },
            'موالح': {
                'yield': 15.0, 'price': 5000,
                'water_needs': 'متوسطة', 'risk': 40,
                'season': 'متعدد', 'duration': '365 يوم',
                'fertilizer_needs': 'متوسط', 'pests': ['حشرة القشرية', 'الذباب الأبيض']
            },
            'عنب': {
                'yield': 8.0, 'price': 8000,
                'water_needs': 'متوسطة', 'risk': 45,
                'season': 'متعدد', 'duration': '180 يوم',
                'fertilizer_needs': 'متوسط', 'pests': ['حشرة العنب', 'العفن الرمادي']
            },
            'تمور': {
                'yield': 10.0, 'price': 10000,
                'water_needs': 'منخفضة', 'risk': 20,
                'season': 'متعدد', 'duration': '365 يوم',
                'fertilizer_needs': 'منخفض', 'pests': ['سوسة النخيل', 'الحفار']
            }
        }
        
        crop_type = scenario['crop_type']
        land_area = scenario['land_area']
        total_cost = scenario['total_cost']
        soil_type = scenario['soil_type'] or 'طينية'
        irrigation_method = scenario['irrigation_method'] or 'تنقيط'
        
        crop_info = crop_data.get(crop_type, {'yield': 2.0, 'price': 5000, 'risk': 35})
        
        # عوامل التربة
        soil_factors = {
            'طيني': {'factor': 1.2, 'risk': -5, 'water_retention': 'عالي'},
            'طينية': {'factor': 1.2, 'risk': -5, 'water_retention': 'عالي'},
            'رملية': {'factor': 0.8, 'risk': 15, 'water_retention': 'منخفض'},
            'سلتي': {'factor': 1.0, 'risk': 0, 'water_retention': 'متوسط'},
            'طينية رملية': {'factor': 1.1, 'risk': -3, 'water_retention': 'جيد'},
            'جيرية': {'factor': 0.9, 'risk': 10, 'water_retention': 'متوسط'}
        }
        
        soil_factor = soil_factors.get(soil_type, {'factor': 1.0, 'risk': 0, 'water_retention': 'متوسط'})
        
        # عوامل الري
        irrigation_factors = {
            'غمر': {'factor': 1.0, 'risk': 5, 'efficiency': 60},
            'رش': {'factor': 1.1, 'risk': 0, 'efficiency': 75},
            'رشاش': {'factor': 1.1, 'risk': 0, 'efficiency': 75},
            'تنقيط': {'factor': 1.2, 'risk': -10, 'efficiency': 90},
            'طبيعي': {'factor': 0.6, 'risk': 25, 'efficiency': 40}
        }
        
        irrigation_factor = irrigation_factors.get(irrigation_method, {'factor': 1.0, 'risk': 0, 'efficiency': 70})
        
        # الحسابات المتقدمة
        base_yield = crop_info['yield']
        adjusted_yield = base_yield * soil_factor['factor'] * irrigation_factor['factor']
        total_yield = adjusted_yield * land_area
        
        # حساب المخاطر
        risk_score = crop_info['risk'] + soil_factor['risk'] + irrigation_factor['risk']
        risk_score = max(10, min(90, risk_score))
        
        risk_level = 'منخفض'
        if risk_score >= 60:
            risk_level = 'عالي'
        elif risk_score >= 40:
            risk_level = 'متوسط'
        
        # الإيرادات والأرباح
        price_per_ton = crop_info['price']
        revenue = total_yield * price_per_ton
        profit = revenue - total_cost
        profitability_ratio = (profit / total_cost * 100) if total_cost > 0 else 0
        
        # تحديث السيناريو في قاعدة البيانات
        cursor.execute('''
            UPDATE scenarios 
            SET expected_yield = ?, risk_score = ?, risk_level = ?,
                expected_price_per_ton = ?, expected_revenue = ?, expected_profit = ?,
                analysis_data = ?, status = 'analyzed'
            WHERE id = ?
        ''', (
            total_yield,
            risk_score,
            risk_level,
            price_per_ton,
            revenue,
            profit,
            json.dumps({
                'detailed_analysis': {
                    'yield_per_feddan': adjusted_yield,
                    'soil_factor': soil_factor,
                    'irrigation_factor': irrigation_factor,
                    'crop_info': crop_info
                }
            }),
            scenario_id
        ))
        
        conn.commit()
        conn.close()
        
        # إنشاء نتيجة التحليل
        result = {
            'summary': {
                'total_cost': total_cost,
                'expected_profit': profit,
                'risk_level': risk_level,
                'risk_score': risk_score,
                'profit_status': 'ربحي' if profit > 0 else 'خاسر',
                'profitability_ratio': round(profitability_ratio, 1)
            },
            'detailed_analysis': {
                'cost_analysis': {
                    'total_cost': total_cost,
                    'cost_per_feddan': round(total_cost / land_area, 2) if land_area > 0 else 0,
                    'breakdown': {
                        'seed': scenario['seed_cost_per_feddan'] * land_area,
                        'fertilizer': scenario['fertilizer_cost_per_feddan'] * land_area,
                        'water': scenario['water_cost_per_feddan'] * land_area,
                        'labor': scenario['labor_cost_per_feddan'] * land_area,
                        'other': scenario['other_costs_per_feddan'] * land_area
                    }
                },
                'risk_analysis': {
                    'score': risk_score,
                    'level': risk_level,
                    'factors': [
                        f'نوع المحصول: {crop_type}',
                        f'نوع التربة: {soil_type}',
                        f'طريقة الري: {irrigation_method}'
                    ],
                    'recommendations': generate_risk_recommendations(risk_level, crop_type)
                },
                'profit_analysis': {
                    'total_revenue': revenue,
                    'net_profit': profit,
                    'profitability_ratio': round(profitability_ratio, 1),
                    'break_even_yield': round(total_cost / price_per_ton, 2) if price_per_ton > 0 else 0
                },
                'yield_analysis': {
                    'yield_per_feddan': round(adjusted_yield, 2),
                    'total_yield': round(total_yield, 2),
                    'expected_price_per_ton': price_per_ton,
                    'market_value': revenue
                },
                'irrigation_analysis': {
                    'level': calculate_irrigation_level(crop_info.get('water_needs', 'متوسطة'), soil_factor['water_retention']),
                    'recommendation': get_irrigation_recommendation(calculate_irrigation_level(crop_info.get('water_needs', 'متوسطة'), soil_factor['water_retention'])),
                    'water_needs': crop_info.get('water_needs', 'متوسطة'),
                    'efficiency': irrigation_factor.get('efficiency', 70)
                }
            },
            'crop_info': crop_info,
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في التحليل: {str(e)}'}), 500

def calculate_irrigation_level(water_needs, soil_retention):
    """حساب مستوى الري المطلوب"""
    levels = {
        'عالية جداً': 90,
        'عالية': 75,
        'متوسطة': 60,
        'منخفضة': 40,
        'منخفض': 40
    }
    
    base_level = levels.get(water_needs, 60)
    
    if soil_retention == 'منخفض':
        base_level += 20
    elif soil_retention == 'عالي':
        base_level -= 10
    
    return min(100, max(0, base_level))

def get_irrigation_recommendation(level):
    """الحصول على توصية الري"""
    if level > 70:
        return 'الري المكثف ضروري'
    elif level > 50:
        return 'الري المنتظم'
    else:
        return 'الري المحدود'

def generate_risk_recommendations(risk_level, crop_type):
    """توليد توصيات للمخاطر"""
    recommendations = []
    
    if risk_level == 'عالي':
        recommendations.extend([
            'تأمين المحصول ضد المخاطر',
            'تنويع المحاصيل',
            'استخدام تقنيات حديثة للري',
            'المراقبة المستمرة للحالة الصحية'
        ])
    elif risk_level == 'متوسط':
        recommendations.extend([
            'تحسين ممارسات الري',
            'استخدام الأسمدة المتوازنة',
            'المراقبة الدورية للآفات'
        ])
    else:
        recommendations.extend([
            'الاستمرار في الممارسات الحالية',
            'المراقبة الروتينية'
        ])
    
    # توصيات خاصة بالمحصول
    if crop_type == 'قمح' and risk_level == 'عالي':
        recommendations.append('رش وقائي ضد الصدأ')
    elif crop_type == 'ذرة' and risk_level == 'عالي':
        recommendations.append('مكافحة مبكرة لدودة الذرة')
    
    return recommendations

# ========== APIs للتحليل الجوي ==========
@app.route('/api/weather/governorates', methods=['GET', 'OPTIONS'])
def get_governorates():
    """الحصول على محافظات مصر"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    governorates = [
        'القاهرة', 'الإسكندرية', 'الجيزة', 'القليوبية', 'بورسعيد', 'السويس',
        'الأقصر', 'أسوان', 'البحر الأحمر', 'الوادي الجديد', 'مطروح',
        'جنوب سيناء', 'شمال سيناء', 'الإسماعيلية', 'الغربية', 'الدقهلية',
        'الشرقية', 'المنوفية', 'البحيرة', 'الفيوم', 'بني سويف', 'المنيا',
        'أسيوط', 'سوهاج', 'قنا', 'دمياط', 'كفر الشيخ'
    ]
    
    return jsonify({'governorates': governorates}), 200

@app.route('/api/weather/cities', methods=['GET', 'OPTIONS'])
def get_cities():
    """الحصول على مدن المحافظة"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    governorate = request.args.get('governorate')
    
    cities_data = {
        'القاهرة': [
            'وسط البلد', 'مصر الجديدة', 'مدينة نصر', 'المعادي', 'الزمالك',
            'المهندسين', 'المرج', 'شبرا', 'السلام', 'الشروق'
        ],
        'الإسكندرية': [
            'المتنزه', 'الأميرية', 'العطارين', 'سيدي جابر', 'سموحة',
            'سيدي بشر', 'العصافرة', 'المندرة', 'المنتزه'
        ],
        'الجيزة': [
            'مدينة الجيزة', 'الدقي', 'العجوزة', 'الهرم', 'إمبابة',
            'الوراق', 'كرداسة', 'البدرشين'
        ],
        'الأقصر': ['مدينة الأقصر', 'الكرم', 'البياضية', 'الطود'],
        'أسوان': ['مدينة أسوان', 'أبو سمبل', 'كوم أمبو', 'دراو'],
        'البحيرة': ['دمنهور', 'كفر الدوار', 'رشيد', 'إدكو', 'أبو المطامير'],
        'الغربية': ['طنطا', 'المحلة الكبرى', 'زفتى', 'سمنود', 'بسيون'],
        'المنيا': ['المنيا', 'ملوي', 'دير مواس', 'مغاغة', 'بني مزار'],
        'سوهاج': ['سوهاج', 'أخميم', 'طهطا', 'البلينا', 'جرجا'],
        'قنا': ['قنا', 'قوص', 'نقادة', 'دشنا', 'فرشوط']
    }
    
    cities = cities_data.get(governorate, [])
    return jsonify({'cities': cities, 'governorate': governorate}), 200

@app.route('/api/weather/current', methods=['GET', 'OPTIONS'])
def get_current_weather():
    """الحصول على الطقس الحالي"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        city = request.args.get('city')
        governorate = request.args.get('governorate')
        
        if not city or not governorate:
            return jsonify({'error': 'المدينة والمحافظة مطلوبتان'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM weather_data 
            WHERE city = ? AND governorate = ?
            ORDER BY last_updated DESC LIMIT 1
        ''', (city, governorate))
        
        weather = cursor.fetchone()
        conn.close()
        
        if weather:
            weather_dict = dict(weather)
            weather_dict['last_updated'] = weather_dict['last_updated']
            weather_dict['season'] = get_current_season()
            return jsonify({'weather': weather_dict}), 200
        
        # إذا لم توجد بيانات، إنشاء بيانات افتراضية
        season = get_current_season()
        
        default_weather = {
            'city': city,
            'governorate': governorate,
            'temperature': generate_temperature(governorate, season),
            'humidity': generate_humidity(governorate),
            'condition': generate_condition(governorate),
            'rain_chance': generate_rain_chance(governorate, season),
            'wind_speed': generate_wind_speed(governorate),
            'pressure': 1013,
            'season': season,
            'last_updated': datetime.now().isoformat()
        }
        
        return jsonify({'weather': default_weather}), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في الحصول على بيانات الطقس: {str(e)}'}), 500

@app.route('/api/weather/forecast', methods=['GET', 'OPTIONS'])
def get_weather_forecast():
    """الحصول على توقعات الطقس"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        city = request.args.get('city')
        governorate = request.args.get('governorate')
        days = int(request.args.get('days', 7))
        
        if not city or not governorate:
            return jsonify({'error': 'المدينة والمحافظة مطلوبتان'}), 400
        
        season = get_current_season()
        
        forecast = []
        for i in range(days):
            date = datetime.now() + timedelta(days=i)
            forecast.append({
                'day': ['الأحد', 'الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'][date.weekday()],
                'date': date.strftime('%Y-%m-%d'),
                'temperature': generate_temperature(governorate, season) + (i % 3) - 1,
                'humidity': generate_humidity(governorate) + (i % 10) - 5,
                'condition': generate_condition(governorate, i),
                'rain_chance': max(0, generate_rain_chance(governorate, season) + (i % 20) - 10),
                'wind_speed': generate_wind_speed(governorate) + (i % 5) - 2
            })
        
        return jsonify({
            'city': city,
            'governorate': governorate,
            'forecast': forecast,
            'season': season
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في الحصول على التوقعات: {str(e)}'}), 500

@app.route('/api/weather/analyze', methods=['POST', 'OPTIONS'])
@token_required
def analyze_weather():
    """تحليل الطقس الزراعي"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        user_id = request.user_id
        
        if not request.is_json:
            return jsonify({'error': 'البيانات يجب أن تكون JSON'}), 400
            
        data = request.get_json()
        
        required_fields = ['governorate', 'city', 'crop_type']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'حقل {field} مطلوب'}), 400
        
        governorate = data['governorate']
        city = data['city']
        crop_type = data['crop_type']
        soil_type = data.get('soil_type')
        irrigation_type = data.get('irrigation_type')
        farm_size = data.get('farm_size')
        forecast_period = data.get('forecast_period', 'week')
        
        # الحصول على بيانات الطقس
        current_weather = get_simulated_weather(city, governorate)
        forecast = get_simulated_forecast(city, governorate, forecast_period)
        
        # توليد النصائح الزراعية
        advice = generate_agricultural_advice(
            crop_type, current_weather, forecast, 
            soil_type, irrigation_type, farm_size
        )
        
        # توليد التنبيهات
        alerts = generate_weather_alerts(current_weather, crop_type)
        
        # حساب مستوى الري
        irrigation_level = calculate_weather_irrigation(
            current_weather, crop_type, soil_type
        )
        
        # حفظ التحليل في قاعدة البيانات
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO weather_analysis 
            (user_id, governorate, city, crop_type, temperature, humidity,
             rain_chance, wind_speed, pressure, condition, forecast_period,
             season, irrigation_level, advice, alerts)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id, governorate, city, crop_type, current_weather['temperature'],
            current_weather['humidity'], current_weather['rain_chance'],
            current_weather['wind_speed'], current_weather['pressure'],
            current_weather['condition'], forecast_period, current_weather['season'],
            irrigation_level, json.dumps(advice), json.dumps(alerts)
        ))
        
        conn.commit()
        analysis_id = cursor.lastrowid
        conn.close()
        
        result = {
            'analysis_id': analysis_id,
            'weather': current_weather,
            'forecast': forecast,
            'advice': advice,
            'alerts': alerts,
            'irrigation': {
                'level': irrigation_level,
                'recommendation': get_irrigation_recommendation(irrigation_level)
            },
            'crop_specific': get_crop_specific_info(crop_type, current_weather['season']),
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في تحليل الطقس: {str(e)}'}), 500

# ========== دوال المحاكاة للطقس ==========
def get_current_season():
    """الحصول على الفصل الحالي"""
    month = datetime.now().month
    if 3 <= month <= 5:
        return 'الربيع'
    elif 6 <= month <= 8:
        return 'الصيف'
    elif 9 <= month <= 11:
        return 'الخريف'
    else:
        return 'الشتاء'

def generate_temperature(governorate, season):
    """توليد درجة حرارة حسب المحافظة والفصل"""
    base_temps = {
        'الصيف': {'جنوب': 38, 'شمال': 32, 'ساحلية': 30},
        'الشتاء': {'جنوب': 20, 'شمال': 15, 'ساحلية': 18},
        'الربيع': {'جنوب': 30, 'شمال': 25, 'ساحلية': 22},
        'الخريف': {'جنوب': 32, 'شمال': 27, 'ساحلية': 25}
    }
    
    region = 'شمال'
    if governorate in ['أسوان', 'الأقصر', 'قنا', 'سوهاج']:
        region = 'جنوب'
    elif governorate in ['الإسكندرية', 'بورسعيد', 'دمياط', 'البحر الأحمر']:
        region = 'ساحلية'
    
    base_temp = base_temps.get(season, {'شمال': 25}).get(region, 25)
    return base_temp + (datetime.now().day % 7) - 3

def generate_humidity(governorate):
    """توليد رطوبة حسب المحافظة"""
    if governorate in ['الإسكندرية', 'بورسعيد', 'دمياط']:
        return 65 + (datetime.now().day % 10)  # ساحلية
    elif governorate in ['أسوان', 'الأقصر', 'الوادي الجديد']:
        return 20 + (datetime.now().day % 10)  # صحراوية
    else:
        return 40 + (datetime.now().day % 15)  # معتدلة

def generate_condition(governorate, day_offset=0):
    """توليد حالة الطقس"""
    conditions = ['مشمس', 'غائم جزئياً', 'غائم', 'ممطر خفيف']
    
    if governorate in ['الإسكندرية', 'بورسعيد']:
        weights = [40, 30, 20, 10]  # ساحلية: فرصة أمطار أعلى
    elif governorate in ['أسوان', 'الأقصر']:
        weights = [80, 15, 5, 0]    # صحراوية: مشمس غالباً
    else:
        weights = [60, 25, 10, 5]   # معتدلة
    
    # استخدام day_offset لجعل التوقعات متنوعة
    index = (day_offset + hash(governorate) % 100) % len(weights)
    return conditions[index]

def generate_rain_chance(governorate, season):
    """توليد فرصة الأمطار"""
    if season in ['الصيف', 'الربيع']:
        base_chance = 10
    else:
        base_chance = 30
    
    if governorate in ['الإسكندرية', 'بورسعيد', 'دمياط']:
        base_chance += 20
    elif governorate in ['أسوان', 'الأقصر', 'الوادي الجديد']:
        base_chance = 5
    
    return min(100, max(0, base_chance + (datetime.now().day % 20)))

def generate_wind_speed(governorate):
    """توليد سرعة الرياح"""
    if governorate in ['البحر الأحمر', 'شمال سيناء', 'جنوب سيناء']:
        return 20 + (datetime.now().day % 15)  # مناطق رياح
    else:
        return 10 + (datetime.now().day % 10)  # معتدلة

def get_simulated_weather(city, governorate):
    """محاكاة بيانات الطقس"""
    season = get_current_season()
    
    return {
        'city': city,
        'governorate': governorate,
        'temperature': generate_temperature(governorate, season),
        'humidity': generate_humidity(governorate),
        'condition': generate_condition(governorate),
        'rain_chance': generate_rain_chance(governorate, season),
        'wind_speed': generate_wind_speed(governorate),
        'pressure': 1013,
        'season': season,
        'last_updated': datetime.now().isoformat()
    }

def get_simulated_forecast(city, governorate, period='week'):
    """محاكاة توقعات الطقس"""
    days = 7 if period == 'week' else 30 if period == 'month' else 1
    season = get_current_season()
    
    forecast = []
    for i in range(days):
        date = datetime.now() + timedelta(days=i)
        forecast.append({
            'day': ['الأحد', 'الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'][date.weekday()],
            'date': date.strftime('%Y-%m-%d'),
            'temperature': generate_temperature(governorate, season) + (i % 5) - 2,
            'humidity': generate_humidity(governorate) + (i % 15) - 7,
            'condition': generate_condition(governorate, i),
            'rain_chance': max(0, generate_rain_chance(governorate, season) + (i % 25) - 12),
            'wind_speed': generate_wind_speed(governorate) + (i % 8) - 4
        })
    
    return forecast

def generate_agricultural_advice(crop_type, weather, forecast, soil_type, irrigation_type, farm_size):
    """توليد نصائح زراعية مخصصة"""
    advice = []
    
    # نصائح حسب الطقس الحالي
    temp = weather['temperature']
    humidity = weather['humidity']
    rain_chance = weather['rain_chance']
    wind_speed = weather['wind_speed']
    season = weather['season']
    
    # درجة الحرارة
    if temp > 35:
        advice.append('درجات حرارة مرتفعة: زيادة الري وتوفير ظل للمحاصيل الحساسة')
    elif temp < 15:
        advice.append('درجات حرارة منخفضة: حماية المحاصيل الحساسة من الصقيع')
    
    # الرطوبة
    if humidity > 70:
        advice.append('رطوبة عالية: زيادة التهوية للوقاية من الأمراض الفطرية')
    elif humidity < 25:
        advice.append('رطوبة منخفضة: زيادة تكرار الري واستخدام المهاد')
    
    # الأمطار
    if rain_chance > 50:
        advice.append('احتمالية أمطار عالية: تأجيل الرش وتجهيز تصريف المياه')
    
    # الرياح
    if wind_speed > 25:
        advice.append('رياح قوية: حماية المحاصيل وتأجيل الرش')
    
    # نصائح حسب الفصل
    season_advice = {
        'الصيف': 'زيادة الري والمراقبة للإجهاد الحراري',
        'الشتاء': 'تقليل الري وحماية المحاصيل من البرد',
        'الربيع': 'الوقت الأمثل للزراعة والتسميد',
        'الخريف': 'تحضير الأرض للزراعة الشتوية'
    }
    advice.append(f'فصل {season}: {season_advice.get(season, "رعاية منتظمة")}')
    
    # نصائح خاصة بالمحصول
    crop_advice = {
        'قمح': 'الري المعتدل، مراقبة الصدأ، تسميد نيتروجيني في مرحلة النمو',
        'ذرة': 'ري منتظم، توفير ظل عند الحرارة الشديدة، مكافحة الحفار',
        'قطن': 'ري عميق، تقليم الأفرع، مكافحة دودة اللوز',
        'أرز': 'غمر بالماء، تسميد متوازن، مكافحة الحشرة القشرية',
        'طماطم': 'ري منتظم، تثبيت النباتات، مكافحة الذبابة البيضاء',
        'بطاطس': 'تربة رطبة، تسميد فوسفاتي، مكافحة الندوة المتأخرة',
        'بصل': 'ري محدود، تهوية جيدة، مكافحة ذبابة البصل',
        'ثوم': 'تربة جيدة الصرف، تسميد متوازن، مكافحة سوس الثوم'
    }
    
    if crop_type in crop_advice:
        advice.append(f'نصائح خاصة بال{crop_type}: {crop_advice[crop_type]}')
    
    # نصائح حسب نوع التربة
    if soil_type:
        soil_advice = {
            'رملية': 'زيادة تكرار الري مع كميات أقل، إضافة مواد عضوية',
            'طينية': 'تقليل تكرار الري، تحسين التهوية',
            'سلتي': 'الري المعتدل، تربة جيدة للزراعة'
        }
        if soil_type in soil_advice:
            advice.append(f'نوع التربة {soil_type}: {soil_advice[soil_type]}')
    
    # نصائح حسب طريقة الري
    if irrigation_type:
        irrigation_advice = {
            'تنقيط': 'نظام فعال، مراقبة الانسداد، توزيع منتظم',
            'رش': 'تجنب الري وقت الرياح، مراقبة التوزيع',
            'غمر': 'توفير مياه، تحسين التصريف'
        }
        if irrigation_type in irrigation_advice:
            advice.append(f'طريقة الري {irrigation_type}: {irrigation_advice[irrigation_type]}')
    
    return advice

def generate_weather_alerts(weather, crop_type):
    """توليد تنبيهات الطقس"""
    alerts = []
    temp = weather['temperature']
    rain_chance = weather['rain_chance']
    wind_speed = weather['wind_speed']
    
    if temp > 38:
        alerts.append({
            'type': 'danger',
            'message': f'حرارة شديدة ({temp}°م) قد تضر بـ {crop_type}',
            'icon': 'fa-temperature-high'
        })
    elif temp < 10:
        alerts.append({
            'type': 'warning',
            'message': f'برودة ({temp}°م) قد تؤثر على نمو {crop_type}',
            'icon': 'fa-temperature-low'
        })
    
    if rain_chance > 70:
        alerts.append({
            'type': 'info',
            'message': 'أمطار غزيرة متوقعة - تأجيل العمليات الزراعية',
            'icon': 'fa-cloud-showers-heavy'
        })
    
    if wind_speed > 30:
        alerts.append({
            'type': 'warning',
            'message': 'رياح شديدة - حماية المحاصيل والمعدات',
            'icon': 'fa-wind'
        })
    
    return alerts

def calculate_weather_irrigation(weather, crop_type, soil_type):
    """حساب مستوى الري بناءً على الطقس والمحصول"""
    base_level = 50
    
    # تأثير درجة الحرارة
    temp = weather['temperature']
    if temp > 35:
        base_level += 30
    elif temp > 25:
        base_level += 15
    elif temp < 15:
        base_level -= 20
    
    # تأثير الرطوبة
    humidity = weather['humidity']
    if humidity < 25:
        base_level += 20
    elif humidity > 60:
        base_level -= 15
    
    # تأثير فرصة الأمطار
    base_level -= weather['rain_chance'] / 2
    
    # تأثير نوع المحصول
    crop_water_needs = {
        'أرز': 30, 'قصب السكر': 25, 'قطن': 15,
        'ذرة': 10, 'قمح': 5, 'تمور': -10
    }
    base_level += crop_water_needs.get(crop_type, 0)
    
    # تأثير نوع التربة
    if soil_type == 'رملية':
        base_level += 15
    elif soil_type == 'طينية':
        base_level -= 10
    
    return max(0, min(100, round(base_level)))

def get_crop_specific_info(crop_type, season):
    """الحصول على معلومات خاصة بالمحصول"""
    info = {
        'قمح': {
            'optimal_temp': '15-25°م',
            'water_needs': 'متوسطة',
            'season': 'شتوي',
            'duration': '180 يوم',
            'harvest_time': 'أبريل-مايو'
        },
        'ذرة': {
            'optimal_temp': '20-30°م',
            'water_needs': 'عالية',
            'season': 'صيفي',
            'duration': '120 يوم',
            'harvest_time': 'أغسطس-سبتمبر'
        },
        'قطن': {
            'optimal_temp': '25-35°م',
            'water_needs': 'عالية',
            'season': 'صيفي',
            'duration': '200 يوم',
            'harvest_time': 'سبتمبر-أكتوبر'
        },
        'أرز': {
            'optimal_temp': '20-35°م',
            'water_needs': 'عالية جداً',
            'season': 'صيفي',
            'duration': '150 يوم',
            'harvest_time': 'سبتمبر-أكتوبر'
        },
        'بطاطس': {
            'optimal_temp': '15-25°م',
            'water_needs': 'متوسطة',
            'season': 'شتوي',
            'duration': '120 يوم',
            'harvest_time': 'مارس-أبريل'
        },
        'طماطم': {
            'optimal_temp': '20-30°م',
            'water_needs': 'متوسطة',
            'season': 'متعدد',
            'duration': '90 يوم',
            'harvest_time': 'متواصل'
        }
    }
    
    return info.get(crop_type, {
        'optimal_temp': '20-30°م',
        'water_needs': 'متوسطة',
        'season': 'متعدد',
        'duration': '90-120 يوم',
        'harvest_time': 'حسب النوع'
    })

# ========== APIs للإحصائيات واللوحة ==========
@app.route('/api/dashboard/stats', methods=['GET'])
@token_required
def get_dashboard_stats():
    """الحصول على إحصائيات لوحة التحكم"""
    try:
        user_id = request.user_id
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # إحصائيات السيناريوهات
        cursor.execute('SELECT COUNT(*) FROM scenarios WHERE user_id = ?', (user_id,))
        total_scenarios = cursor.fetchone()[0]
        
        cursor.execute('SELECT SUM(total_cost) FROM scenarios WHERE user_id = ?', (user_id,))
        total_cost = cursor.fetchone()[0] or 0
        
        cursor.execute('SELECT COUNT(*) FROM scenarios WHERE user_id = ? AND expected_profit > 0', (user_id,))
        profitable_scenarios = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM scenarios WHERE user_id = ? AND risk_level = "عالي"', (user_id,))
        high_risk_scenarios = cursor.fetchone()[0]
        
        # آخر السيناريوهات
        cursor.execute('''
            SELECT * FROM scenarios 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT 5
        ''', (user_id,))
        
        recent_scenarios = cursor.fetchall()
        
        # التحليلات الجوية الأخيرة
        cursor.execute('''
            SELECT * FROM weather_analysis 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT 3
        ''', (user_id,))
        
        recent_weather = cursor.fetchall()
        
        conn.close()
        
        # معالجة البيانات
        recent_scenarios_list = []
        for scenario in recent_scenarios:
            recent_scenarios_list.append({
                'id': scenario['id'],
                'name': scenario['name'],
                'crop_type': scenario['crop_type'],
                'profit': scenario['expected_profit'],
                'risk': scenario['risk_level']
            })
        
        recent_weather_list = []
        for weather in recent_weather:
            recent_weather_list.append({
                'id': weather['id'],
                'city': weather['city'],
                'crop_type': weather['crop_type'],
                'temperature': weather['temperature'],
                'created_at': weather['created_at']
            })
        
        # بيانات السوق
        market_data = {
            'قمح': {'price': 8000, 'change': 2.5},
            'ذرة': {'price': 6000, 'change': -1.2},
            'قطن': {'price': 15000, 'change': 3.8},
            'طماطم': {'price': 2000, 'change': 0.5},
            'أرز': {'price': 7000, 'change': 1.5},
            'بطاطس': {'price': 3000, 'change': -0.5}
        }
        
        return jsonify({
            'stats': {
                'total_scenarios': total_scenarios,
                'total_investment': total_cost,
                'profitable_scenarios': profitable_scenarios,
                'high_risk_scenarios': high_risk_scenarios,
                'success_rate': round((profitable_scenarios / total_scenarios * 100) if total_scenarios > 0 else 0, 1)
            },
            'recent_scenarios': recent_scenarios_list,
            'recent_weather': recent_weather_list,
            'market_data': market_data,
            'nile_level': 75,
            'season': get_current_season(),
            'weather_alerts': [
                {'type': 'info', 'message': 'مستوى النيل جيد', 'icon': 'fa-water'},
                {'type': 'warning', 'message': 'ارتفاع درجات الحرارة متوقع', 'icon': 'fa-temperature-high'}
            ]
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في الحصول على الإحصائيات: {str(e)}'}), 500

@app.route('/api/market/prices', methods=['GET', 'OPTIONS'])
def get_market_prices():
    """الحصول على أسعار المحاصيل"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT crop_type, price, change_percent, unit, last_updated 
            FROM market_data 
            ORDER BY last_updated DESC
        ''')
        
        prices = cursor.fetchall()
        conn.close()
        
        prices_list = []
        for price in prices:
            prices_list.append({
                'crop': price['crop_type'],
                'price': price['price'],
                'change': price['change_percent'],
                'unit': price['unit'],
                'trend': 'up' if price['change_percent'] > 0 else 'down' if price['change_percent'] < 0 else 'stable',
                'last_updated': price['last_updated']
            })
        
        return jsonify({'prices': prices_list}), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في الحصول على الأسعار: {str(e)}'}), 500

# ========== APIs للمساعدة والتقارير ==========
@app.route('/api/help/crops', methods=['GET', 'OPTIONS'])
def get_crops_info():
    """الحصول على معلومات جميع المحاصيل"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    crops_info = {
        'قمح': {
            'description': 'محصول شتوي رئيسي في مصر',
            'water_needs': 'متوسطة',
            'season': 'شتوي',
            'duration': '180 يوم',
            'optimal_temp': '15-25°م',
            'common_diseases': ['صدأ الأوراق', 'السوس'],
            'fertilizer': 'نيتروجين، فوسفات',
            'irrigation': 'ري معتدل',
            'profitability': 'متوسطة'
        },
        'ذرة': {
            'description': 'محصول صيفي مهم للإنسان والحيوان',
            'water_needs': 'عالية',
            'season': 'صيفي',
            'duration': '120 يوم',
            'optimal_temp': '20-30°م',
            'common_diseases': ['دودة الذرة', 'الحفار'],
            'fertilizer': 'نيتروجين، بوتاسيوم',
            'irrigation': 'ري منتظم',
            'profitability': 'جيدة'
        },
        'قطن': {
            'description': 'محصول صيفي اقتصادي مهم',
            'water_needs': 'عالية',
            'season': 'صيفي',
            'duration': '200 يوم',
            'optimal_temp': '25-35°م',
            'common_diseases': ['دودة اللوز', 'العنكبوت الأحمر'],
            'fertilizer': 'نيتروجين، فوسفات',
            'irrigation': 'ري عميق',
            'profitability': 'عالية'
        },
        'أرز': {
            'description': 'محصول صيفي يحتاج مياه غزيرة',
            'water_needs': 'عالية جداً',
            'season': 'صيفي',
            'duration': '150 يوم',
            'optimal_temp': '20-35°م',
            'common_diseases': ['ندوة الأرز', 'الحشرة القشرية'],
            'fertilizer': 'نيتروجين، سليكون',
            'irrigation': 'غمر',
            'profitability': 'متوسطة'
        },
        'بطاطس': {
            'description': 'محصول شتوي غذائي أساسي',
            'water_needs': 'متوسطة',
            'season': 'شتوي',
            'duration': '120 يوم',
            'optimal_temp': '15-25°م',
            'common_diseases': ['الندوة المتأخرة', 'حفار ساق البطاطس'],
            'fertilizer': 'فوسفات، بوتاسيوم',
            'irrigation': 'ري معتدل',
            'profitability': 'جيدة'
        },
        'طماطم': {
            'description': 'محصول متعدد المواسم',
            'water_needs': 'متوسطة',
            'season': 'متعدد',
            'duration': '90 يوم',
            'optimal_temp': '20-30°م',
            'common_diseases': ['ذبابة الفاكهة', 'البياض الدقيقي'],
            'fertilizer': 'نيتروجين، فوسفات',
            'irrigation': 'ري منتظم',
            'profitability': 'جيدة'
        }
    }
    
    return jsonify({'crops': crops_info}), 200

@app.route('/api/report/scenario/<int:scenario_id>', methods=['GET'])
@token_required
def get_scenario_report(scenario_id):
    """توليد تقرير مفصل للسيناريو"""
    try:
        user_id = request.user_id
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM scenarios 
            WHERE id = ? AND user_id = ?
        ''', (scenario_id, user_id))
        
        scenario = cursor.fetchone()
        conn.close()
        
        if not scenario:
            return jsonify({'error': 'السيناريو غير موجود'}), 404
        
        # توليد التقرير
        report = {
            'header': {
                'title': f'تقرير السيناريو: {scenario["name"]}',
                'date': datetime.now().strftime('%Y-%m-%d'),
                'generated_by': 'المنصة الزراعية الذكية'
            },
            'basic_info': {
                'المحصول': scenario['crop_type'],
                'المساحة': f'{scenario["land_area"]} فدان',
                'نوع التربة': scenario['soil_type'] or 'غير محدد',
                'طريقة الري': scenario['irrigation_method'] or 'غير محدد',
                'تاريخ الزراعة': scenario['planting_date'] or 'غير محدد',
                'تاريخ الإنشاء': scenario['created_at']
            },
            'financial_analysis': {
                'التكلفة الإجمالية': f'{scenario["total_cost"]:,.0f} جنيه',
                'الإيرادات المتوقعة': f'{scenario["expected_revenue"]:,.0f} جنيه',
                'الربح المتوقع': f'{scenario["expected_profit"]:,.0f} جنيه',
                'معدل الربحية': f'{((scenario["expected_profit"] / scenario["total_cost"]) * 100) if scenario["total_cost"] > 0 else 0:.1f}%'
            },
            'risk_analysis': {
                'مستوى المخاطر': scenario['risk_level'] or 'غير محلل',
                'درجة المخاطر': scenario['risk_score'] or 0
            },
            'yield_analysis': {
                'الإنتاجية المتوقعة': f'{scenario["expected_yield"]:,.1f} طن',
                'سعر الطن المتوقع': f'{scenario["expected_price_per_ton"]:,.0f} جنيه'
            },
            'recommendations': generate_report_recommendations(scenario),
            'footer': {
                'note': 'هذا التقرير تم إنشاؤه آلياً بناءً على البيانات المدخلة',
                'contact': 'للاستفسارات: info@agriculture-platform.com',
                'generation_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        }
        
        return jsonify({'report': report}), 200
        
    except Exception as e:
        return jsonify({'error': f'خطأ في توليد التقرير: {str(e)}'}), 500

def generate_report_recommendations(scenario):
    """توليد توصيات للتقرير"""
    recommendations = []
    
    profit = scenario['expected_profit'] or 0
    risk_level = scenario['risk_level']
    crop_type = scenario['crop_type']
    
    if profit > 0:
        recommendations.append('✅ المشروع مربح - يمكن المضي قدماً في التنفيذ')
    else:
        recommendations.append('⚠️ المشروع غير مربح - مراجعة التكاليف أو المحصول')
    
    if risk_level == 'عالي':
        recommendations.append('⚠️ مخاطر عالية - النظر في تأمين المحصول')
    elif risk_level == 'متوسط':
        recommendations.append('ℹ️ مخاطر متوسطة - المراقبة المستمرة مطلوبة')
    else:
        recommendations.append('✅ مخاطر منخفضة - الظروف مناسبة')
    
    # توصيات حسب المحصول
    crop_recommendations = {
        'قمح': ['تسميد نيتروجيني في مرحلة النمو', 'مراقبة الصدأ'],
        'ذرة': ['ري منتظم', 'مكافحة الحفار مبكراً'],
        'قطن': ['تقليم الأفرع', 'مكافحة دودة اللوز'],
        'أرز': ['غمر بالماء', 'مكافحة الحشرة القشرية'],
        'بطاطس': ['تربة رطبة', 'مكافحة الندوة المتأخرة'],
        'طماطم': ['تثبيت النباتات', 'مكافحة الذبابة البيضاء']
    }
    
    if crop_type in crop_recommendations:
        for rec in crop_recommendations[crop_type]:
            recommendations.append(f'🌱 {rec}')
    
    return recommendations

# ========== APIs للنظام ==========
@app.route('/api/system/status', methods=['GET', 'OPTIONS'])
def system_status():
    """حالة النظام"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM users')
        users_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM scenarios')
        scenarios_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM weather_analysis')
        weather_count = cursor.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'status': 'running',
            'version': '2.1.0',
            'database': 'agriculture.db',
            'stats': {
                'users': users_count,
                'scenarios': scenarios_count,
                'weather_analysis': weather_count,
                'active_connections': 1
            },
            'timestamp': datetime.now().isoformat(),
            'uptime': '24/7',
            'server_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'endpoints': [
                '/api/register - POST - تسجيل مستخدم جديد',
                '/api/login - POST - تسجيل دخول',
                '/api/profile - GET - الملف الشخصي',
                '/api/scenarios - GET/POST - إدارة السيناريوهات',
                '/api/analyze - POST - تحليل السيناريو',
                '/api/weather/* - GET - بيانات الطقس',
                '/api/dashboard/stats - GET - إحصائيات لوحة التحكم',
                '/api/market/prices - GET - أسعار المحاصيل',
                '/api/help/crops - GET - معلومات المحاصيل'
            ]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/test', methods=['GET', 'OPTIONS'])
def test():
    """اختبار الاتصال"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    return jsonify({
        'status': 'success',
        'message': '✅ الخادم يعمل بشكل صحيح',
        'timestamp': datetime.now().isoformat(),
        'version': '2.1.0',
        'database': 'agriculture.db',
        'api_count': 15
    }), 200

@app.route('/api/test/auth', methods=['GET'])
@token_required
def test_auth():
    """اختبار المصادقة"""
    return jsonify({
        'status': 'success',
        'message': '✅ المصادقة تعمل بشكل صحيح',
        'user_id': request.user_id,
        'timestamp': datetime.now().isoformat()
    }), 200

# ========== الصفحات الثابتة ==========
@app.route('/')
def index():
    """الصفحة الرئيسية"""
    return app.send_static_file('index.html')

@app.route('/<path:path>')
def serve_static(path):
    """خدمة الملفات الثابتة"""
    return app.send_static_file(path)

# ========== الـ 404 ==========
@app.errorhandler(404)
def not_found(e):
    """معالجة الصفحات غير الموجودة"""
    if request.path.startswith('/api/'):
        return jsonify({'error': 'API غير موجود'}), 404
    return app.send_static_file('index.html')

# ========== التشغيل ==========
if __name__ == '__main__':
    # تهيئة قاعدة البيانات
    init_db()
    
    print("=" * 70)
    print("🚀 بدأ تشغيل المنصة الزراعية الذكية - النسخة المتكاملة 2.1.0")
    print("=" * 70)
    print("\n📊 معلومات النظام:")
    print("   - المنفذ: 5000")
    print("   - العنوان: http://localhost:5000")
    print("   - قاعدة البيانات: agriculture.db")
    print("   - الواجهة: React + Flask + SQLite")
    print("\n🎯 المميزات المتوفرة:")
    print("   1. ✅ نظام المصادقة الكامل (تسجيل/دخول/ملف شخصي)")
    print("   2. ✅ إدارة السيناريوهات الزراعية (إنشاء/قراءة/تحديث/حذف)")
    print("   3. ✅ التحليل المالي والمخاطر المتقدم")
    print("   4. ✅ نظام التحليل الجوي المتقدم")
    print("   5. ✅ النصائح الزراعية المخصصة حسب المحصول والمنطقة")
    print("   6. ✅ لوحة التحكم والإحصائيات الشاملة")
    print("   7. ✅ تقارير تفصيلية للسيناريوهات")
    print("   8. ✅ بيانات سوق المحاصيل (أسعار، توقعات)")
    print("   9. ✅ معلومات شاملة عن المحاصيل")
    print("   10. ✅ واجهة API كاملة مع CORS")
    print("\n🔗 نقاط الوصول الرئيسية (API Endpoints):")
    print("   - POST   /api/register     - تسجيل مستخدم جديد")
    print("   - POST   /api/login        - تسجيل دخول")
    print("   - GET    /api/profile      - الملف الشخصي")
    print("   - GET    /api/scenarios    - سيناريوهاتي")
    print("   - POST   /api/scenarios    - إنشاء سيناريو")
    print("   - POST   /api/analyze      - تحليل سيناريو")
    print("   - GET    /api/weather/*    - بيانات الطقس")
    print("   - GET    /api/dashboard/*  - لوحة التحكم")
    print("   - GET    /api/market/*     - أسعار المحاصيل")
    print("   - GET    /api/help/*       - معلومات مساعدة")
    print("\n🎮 للبدء:")
    print("   1. افتح http://localhost:5000 في المتصفح")
    print("   2. سجل حساب جديد أو سجل الدخول")
    print("   3. ابدأ بإنشاء وتحليل سيناريوهاتك")
    print("   4. استمتع بميزات التحليل الجوي والنصائح الزراعية")
    print("=" * 70)
    
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)