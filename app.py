#!/usr/bin/env python3
"""日记本 Web 应用 - 支持本地SQLite和线上PostgreSQL"""
import os
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_required, current_user
import markdown
from models import init_db, User, Diary
from auth import auth_bp

app = Flask(__name__)

# 秘密钥匙：优先使用环境变量，本地开发时使用固定值
app.secret_key = os.environ.get('SECRET_KEY', 'local-dev-secret-key-change-in-production')

# Flask-Login 配置
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录'

@login_manager.user_loader
def load_user(user_id):
    return User.get(int(user_id))

# 注册认证蓝图
app.register_blueprint(auth_bp)

# Markdown 过滤器
@app.template_filter('md')
def md_filter(text):
    return markdown.markdown(text, extensions=['fenced_code', 'tables'])

# 首页 - 日记列表
@app.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page
    
    diaries = Diary.get_all_by_user(current_user.id, limit=per_page, offset=offset)
    total = Diary.count_by_user(current_user.id)
    total_pages = (total + per_page - 1) // per_page
    
    return render_template('index.html', 
                          diaries=diaries, 
                          page=page, 
                          total_pages=total_pages)

# 写新日记
@app.route('/write', methods=['GET', 'POST'])
@login_required
def write():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '')
        mood = request.form.get('mood', 'neutral')
        weather = request.form.get('weather', 'sunny')
        
        if not title:
            title = '无标题日记'
        if not content:
            flash('请输入日记内容', 'error')
            return render_template('edit.html', diary=None)
        
        Diary.create(current_user.id, title, content, mood, weather)
        flash('日记保存成功！', 'success')
        return redirect(url_for('index'))
    
    return render_template('edit.html', diary=None)

# 查看日记
@app.route('/view/<int:diary_id>')
@login_required
def view(diary_id):
    diary = Diary.get_by_id(diary_id, current_user.id)
    if not diary:
        flash('日记不存在', 'error')
        return redirect(url_for('index'))
    return render_template('view.html', diary=diary)

# 编辑日记
@app.route('/edit/<int:diary_id>', methods=['GET', 'POST'])
@login_required
def edit(diary_id):
    diary = Diary.get_by_id(diary_id, current_user.id)
    if not diary:
        flash('日记不存在', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '')
        mood = request.form.get('mood', 'neutral')
        weather = request.form.get('weather', 'sunny')
        
        if not title:
            title = '无标题日记'
        if not content:
            flash('请输入日记内容', 'error')
            return render_template('edit.html', diary=diary)
        
        Diary.update(diary_id, current_user.id, title, content, mood, weather)
        flash('日记更新成功！', 'success')
        return redirect(url_for('view', diary_id=diary_id))
    
    return render_template('edit.html', diary=diary)

# 删除日记
@app.route('/delete/<int:diary_id>', methods=['POST'])
@login_required
def delete(diary_id):
    if Diary.delete(diary_id, current_user.id):
        flash('日记已删除', 'info')
    else:
        flash('删除失败', 'error')
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'true').lower() == 'true'
    host = '0.0.0.0' if os.environ.get('RENDER') else '127.0.0.1'
    
    print("=" * 50)
    print("日记本应用启动成功！")
    print(f"访问地址: http://{host}:{port}")
    print("=" * 50)
    
    app.run(host=host, port=port, debug=debug)