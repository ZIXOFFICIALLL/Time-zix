from flask import Flask, request, jsonify
from datetime import datetime
import secrets
from models import db, ActivationCode
from database import init_db

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///activation_codes.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# تهيئة قاعدة البيانات
init_db(app)

# وظيفة لإنشاء كود تفعيل عشوائي
def generate_activation_code():
    return secrets.token_hex(8).upper()

# الصفحة الرئيسية
@app.route('/')
def index():
    return jsonify({
        'message': 'مرحباً بك في نظام إدارة أكواد التفعيل',
        'endpoints': {
            'get_all_codes': '/codes (GET) - الحصول على جميع الأكواد',
            'get_code': '/codes/<id> (GET) - الحصول على كود محدد',
            'create_code': '/codes (POST) - إنشاء كود جديد',
            'update_code': '/codes/<id> (PUT) - تحديث كود',
            'delete_code': '/codes/<id> (DELETE) - حذف كود',
            'validate_code': '/validate (GET) - التحقق من صحة كود'
        }
    })

# الحصول على جميع أكواد التفعيل
@app.route('/codes', methods=['GET'])
def get_activation_codes():
    try:
        codes = ActivationCode.query.order_by(ActivationCode.created_at.desc()).all()
        
        return jsonify({
            'success': True,
            'count': len(codes),
            'codes': [code.to_dict() for code in codes]
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'حدث خطأ: {str(e)}'}), 500

# الحصول على كود تفعيل محدد
@app.route('/codes/<int:code_id>', methods=['GET'])
def get_activation_code(code_id):
    try:
        code = ActivationCode.query.get(code_id)
        
        if not code:
            return jsonify({'success': False, 'error': 'كود التفعيل غير موجود'}), 404
        
        return jsonify({
            'success': True,
            'code': code.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'حدث خطأ: {str(e)}'}), 500

# إنشاء كود تفعيل جديد
@app.route('/codes', methods=['POST'])
def create_activation_code():
    try:
        data = request.get_json()
        
        # التحقق من البيانات المطلوبة
        if not data.get('username') or not data.get('password'):
            return jsonify({'success': False, 'error': 'يجب تقديم اسم المستخدم وكلمة المرور'}), 400
        
        if not data.get('expiration_date'):
            return jsonify({'success': False, 'error': 'يجب تحديد تاريخ انتهاء الصلاحية'}), 400
        
        # تحويل تاريخ الانتهاء
        try:
            expiration_date = datetime.fromisoformat(data['expiration_date'].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'success': False, 'error': 'صيغة التاريخ غير صحيحة. استخدم الصيغة ISO (YYYY-MM-DDTHH:MM:SS)'}), 400
        
        # إنشاء كود التفعيل
        code = generate_activation_code()
        
        # حفظ كود التفعيل في قاعدة البيانات
        activation_code = ActivationCode(
            code=code,
            username=data['username'],
            password=data['password'],
            associated_name=data.get('associated_name'),
            expiration_date=expiration_date
        )
        
        db.session.add(activation_code)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم إنشاء كود التفعيل بنجاح',
            'code': activation_code.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': f'حدث خطأ: {str(e)}'}), 500

# تحديث كود التفعيل (تغيير الاسم المرتبط)
@app.route('/codes/<int:code_id>', methods=['PUT'])
def update_activation_code(code_id):
    try:
        code = ActivationCode.query.get(code_id)
        
        if not code:
            return jsonify({'success': False, 'error': 'كود التفعيل غير موجود'}), 404
        
        data = request.get_json()
        
        if 'associated_name' in data:
            code.associated_name = data['associated_name']
        
        if 'expiration_date' in data:
            try:
                code.expiration_date = datetime.fromisoformat(data['expiration_date'].replace('Z', '+00:00'))
            except ValueError:
                return jsonify({'success': False, 'error': 'صيغة التاريخ غير صحيحة'}), 400
        
        if 'is_active' in data:
            code.is_active = bool(data['is_active'])
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم تحديث كود التفعيل بنجاح',
            'code': code.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': f'حدث خطأ: {str(e)}'}), 500

# حذف كود التفعيل
@app.route('/codes/<int:code_id>', methods=['DELETE'])
def delete_activation_code(code_id):
    try:
        code = ActivationCode.query.get(code_id)
        
        if not code:
            return jsonify({'success': False, 'error': 'كود التفعيل غير موجود'}), 404
        
        db.session.delete(code)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم حذف كود التفعيل بنجاح'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': f'حدث خطأ: {str(e)}'}), 500

# التحقق من صحة كود التفعيل
@app.route('/validate', methods=['GET'])
def validate_activation_code():
    try:
        code = request.args.get('code')
        username = request.args.get('username')
        password = request.args.get('password')
        
        if not code or not username or not password:
            return jsonify({'success': False, 'error': 'يجب تقديم الكود واسم المستخدم وكلمة المرور'}), 400
        
        activation_code = ActivationCode.query.filter_by(code=code, username=username).first()
        
        if not activation_code:
            return jsonify({'success': False, 'error': 'كود التفعيل غير صحيح'}), 404
        
        if activation_code.password != password:
            return jsonify({'success': False, 'error': 'كلمة المرور غير صحيحة'}), 401
        
        if not activation_code.is_active:
            return jsonify({'success': False, 'error': 'كود التفعيل غير مفعل'}), 403
        
        if activation_code.is_expired():
            return jsonify({'success': False, 'error': 'كود التفعيل منتهي الصلاحية'}), 403
        
        return jsonify({
            'success': True,
            'message': 'كود التفعيل صالح',
            'code': activation_code.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'حدث خطأ: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True)