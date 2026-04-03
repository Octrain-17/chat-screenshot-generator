import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from PIL import Image, ImageDraw, ImageFont, ImageTk
import os
import pickle


class ChatGenerator:
    def __init__(self, root):
        self.root = root
        self.root.title("聊天截图生成器 - 捡手机文学工具")
        self.root.geometry("1100x750")

        # 存储对话数据 (发送者, 消息内容)
        self.messages = []

        # 角色配置
        self.roles = {
            '角色': {
                'avatar_color': '#4A90E2',
                'side': 'left',
                'avatar_path': None
            },
            '我': {
                'avatar_color': '#95EC69',
                'side': 'right',
                'avatar_path': None
            },
        }

        # 头像缓存
        self.avatar_cache = {}

        # 配置文件路径
        self.config_file = 'role_avatars.pkl'
        self.roles_file = 'custom_roles.pkl'  # 新增：保存自定义角色

        # 加载保存的头像配置和自定义角色
        self.load_role_avatars()
        self.load_custom_roles()

        self.setup_ui()

    def setup_ui(self):
        """创建界面"""
        # 创建左右两个主要区域
        left_frame = ttk.Frame(self.root, width=450)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        right_frame = ttk.Frame(self.root, width=550)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # ========== 左侧：编辑区 ==========
        ttk.Label(left_frame, text="对话编辑器", font=('Arial', 14, 'bold')).pack(pady=5)

        # 对话列表
        ttk.Label(left_frame, text="对话列表：").pack(anchor=tk.W)

        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.chat_listbox = tk.Listbox(list_frame, height=12, font=('微软雅黑', 11),
                                       yscrollcommand=scrollbar.set)
        self.chat_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.chat_listbox.yview)

        # 按钮
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="删除最后一条", command=self.delete_last).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="清空所有", command=self.clear_all).pack(side=tk.LEFT, padx=2)

        # ========== 角色管理区域 ==========
        role_manager_frame = ttk.LabelFrame(left_frame, text="角色管理", padding=5)
        role_manager_frame.pack(fill=tk.X, pady=10)

        # 角色选择 + 管理按钮
        role_select_frame = ttk.Frame(role_manager_frame)
        role_select_frame.pack(fill=tk.X, pady=5)

        ttk.Label(role_select_frame, text="当前角色：").pack(side=tk.LEFT)
        self.role_var = tk.StringVar(value='角色')
        self.role_combo = ttk.Combobox(role_select_frame, textvariable=self.role_var,
                                       values=list(self.roles.keys()), width=12)
        self.role_combo.pack(side=tk.LEFT, padx=5)
        self.role_combo.bind('<<ComboboxSelected>>', self.on_role_selected)

        # 角色管理按钮
        ttk.Button(role_select_frame, text="➕ 新建角色", command=self.create_new_role, width=10).pack(side=tk.LEFT,
                                                                                                      padx=2)
        ttk.Button(role_select_frame, text="✏️ 编辑", command=self.edit_role, width=6).pack(side=tk.LEFT, padx=2)
        ttk.Button(role_select_frame, text="🗑️ 删除", command=self.delete_role, width=6).pack(side=tk.LEFT, padx=2)

        # 角色头像设置区域
        avatar_frame = ttk.Frame(role_manager_frame)
        avatar_frame.pack(fill=tk.X, pady=5)

        self.role_avatar_label = ttk.Label(avatar_frame, text="当前头像：无")
        self.role_avatar_label.pack(side=tk.LEFT, padx=5)

        self.role_avatar_preview = ttk.Label(avatar_frame, text="⚪")
        self.role_avatar_preview.pack(side=tk.LEFT, padx=5)

        ttk.Button(avatar_frame, text="设置头像", command=self.set_role_avatar, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(avatar_frame, text="清除头像", command=self.clear_role_avatar, width=8).pack(side=tk.LEFT, padx=2)

        # 角色位置提示
        ttk.Label(role_manager_frame, text="💡 提示：左侧角色在左边气泡，右侧角色在右边气泡",
                  foreground='gray', font=('微软雅黑', 9)).pack(pady=2)

        # ========== 添加消息区域 ==========
        add_frame = ttk.LabelFrame(left_frame, text="添加新消息", padding=5)
        add_frame.pack(fill=tk.X, pady=10)

        ttk.Label(add_frame, text="发送者：").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.sender_var = tk.StringVar(value='角色')
        self.sender_combo = ttk.Combobox(add_frame, textvariable=self.sender_var,
                                         values=list(self.roles.keys()), width=15)
        self.sender_combo.grid(row=0, column=1, pady=5, padx=5)

        ttk.Label(add_frame, text="消息内容：").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.message_entry = tk.Text(add_frame, height=3, width=45, font=('微软雅黑', 11))
        self.message_entry.grid(row=1, column=1, columnspan=3, pady=5, padx=5)

        ttk.Button(add_frame, text="➕ 添加消息", command=self.add_message,
                   style='Accent.TButton').grid(row=2, column=1, columnspan=2, pady=10)

        # 预览控制
        preview_frame = ttk.Frame(left_frame)
        preview_frame.pack(fill=tk.X, pady=10)
        ttk.Button(preview_frame, text="🔄 刷新预览", command=self.update_preview,
                   width=15).pack(side=tk.LEFT, padx=5)

        # ========== 右侧：预览区 ==========
        ttk.Label(right_frame, text="实时预览", font=('Arial', 14, 'bold')).pack(pady=5)

        # 聊天标题设置
        title_frame = ttk.Frame(right_frame)
        title_frame.pack(fill=tk.X, pady=5)

        ttk.Label(title_frame, text="聊天标题：").pack(side=tk.LEFT)
        self.chat_title_var = tk.StringVar(value="角色")
        self.chat_title_entry = ttk.Entry(title_frame, textvariable=self.chat_title_var, width=25)
        self.chat_title_entry.pack(side=tk.LEFT, padx=5)
        self.chat_title_entry.bind('<KeyRelease>', lambda e: self.update_preview())

        ttk.Label(title_frame, text="（显示在顶部中间）", foreground='gray').pack(side=tk.LEFT, padx=5)

        # 预览画布
        preview_canvas_frame = ttk.Frame(right_frame)
        preview_canvas_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.preview_canvas = tk.Canvas(preview_canvas_frame, bg='#E5E5E5', width=500, height=550)
        self.preview_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        preview_scrollbar = ttk.Scrollbar(preview_canvas_frame, orient=tk.VERTICAL,
                                          command=self.preview_canvas.yview)
        preview_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.preview_canvas.configure(yscrollcommand=preview_scrollbar.set)

        # 导出按钮
        export_frame = ttk.Frame(right_frame)
        export_frame.pack(fill=tk.X, pady=10)
        ttk.Button(export_frame, text="💾 导出为图片", command=self.export_image,
                   style='Accent.TButton', width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(export_frame, text="💾 保存项目", command=self.save_project,
                   width=12).pack(side=tk.LEFT, padx=5)
        ttk.Button(export_frame, text="📂 加载项目", command=self.load_project,
                   width=12).pack(side=tk.LEFT, padx=5)

        # 状态栏
        self.status_bar = ttk.Label(self.root, text="就绪 | 可以创建新角色、设置头像",
                                    relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # 初始更新
        self.on_role_selected()
        self.update_preview()

    def create_new_role(self):
        """创建新角色"""
        dialog = tk.Toplevel(self.root)
        dialog.title("创建新角色")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="角色名称：", font=('微软雅黑', 11)).pack(pady=(20, 5))
        name_entry = ttk.Entry(dialog, font=('微软雅黑', 11), width=20)
        name_entry.pack(pady=5)

        ttk.Label(dialog, text="角色位置：", font=('微软雅黑', 11)).pack(pady=10)
        side_var = tk.StringVar(value='left')
        ttk.Radiobutton(dialog, text="左侧（对方）", variable=side_var, value='left').pack()
        ttk.Radiobutton(dialog, text="右侧（自己）", variable=side_var, value='right').pack()

        ttk.Label(dialog, text="头像颜色：", font=('微软雅黑', 11)).pack(pady=10)
        color_frame = ttk.Frame(dialog)
        color_frame.pack()

        colors = ['#4A90E2', '#95EC69', '#E91E63', '#FF9800', '#9C27B0', '#FF5722', '#00BCD4', '#8BC34A']
        color_var = tk.StringVar(value='#4A90E2')

        def set_color(c):
            color_var.set(c)

        for i, c in enumerate(colors):
            btn = tk.Button(color_frame, bg=c, width=4, height=1,
                            command=lambda col=c: set_color(col))
            btn.grid(row=i // 4, column=i % 4, padx=3, pady=3)

        def save_role():
            name = name_entry.get().strip()
            if not name:
                messagebox.showwarning("提示", "请输入角色名称")
                return
            if name in self.roles:
                messagebox.showwarning("提示", f"角色「{name}」已存在")
                return

            self.roles[name] = {
                'avatar_color': color_var.get(),
                'side': side_var.get(),
                'avatar_path': None
            }

            # 更新下拉框
            self.update_role_combos()
            self.save_custom_roles()

            self.role_var.set(name)
            self.sender_var.set(name)
            self.on_role_selected()

            messagebox.showinfo("成功", f"角色「{name}」已创建")
            dialog.destroy()

        ttk.Button(dialog, text="创建", command=save_role, style='Accent.TButton').pack(pady=20)

    def edit_role(self):
        """编辑角色"""
        role = self.role_var.get()
        if role == '我':
            messagebox.showwarning("提示", "「我」是默认角色，不能编辑")
            return

        dialog = tk.Toplevel(self.root)
        dialog.title(f"编辑角色 - {role}")
        dialog.geometry("400x280")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="角色名称：", font=('微软雅黑', 11)).pack(pady=(20, 5))
        name_entry = ttk.Entry(dialog, font=('微软雅黑', 11), width=20)
        name_entry.insert(0, role)
        name_entry.pack(pady=5)

        ttk.Label(dialog, text="角色位置：", font=('微软雅黑', 11)).pack(pady=10)
        side_var = tk.StringVar(value=self.roles[role]['side'])
        ttk.Radiobutton(dialog, text="左侧（对方）", variable=side_var, value='left').pack()
        ttk.Radiobutton(dialog, text="右侧（自己）", variable=side_var, value='right').pack()

        ttk.Label(dialog, text="头像颜色：", font=('微软雅黑', 11)).pack(pady=10)
        color_frame = ttk.Frame(dialog)
        color_frame.pack()

        colors = ['#4A90E2', '#95EC69', '#E91E63', '#FF9800', '#9C27B0', '#FF5722', '#00BCD4', '#8BC34A']
        color_var = tk.StringVar(value=self.roles[role]['avatar_color'])

        def set_color(c):
            color_var.set(c)

        for i, c in enumerate(colors):
            btn = tk.Button(color_frame, bg=c, width=4, height=1,
                            command=lambda col=c: set_color(col))
            btn.grid(row=i // 4, column=i % 4, padx=3, pady=3)

        def save_edit():
            new_name = name_entry.get().strip()
            if not new_name:
                messagebox.showwarning("提示", "请输入角色名称")
                return
            if new_name != role and new_name in self.roles:
                messagebox.showwarning("提示", f"角色「{new_name}」已存在")
                return

            # 更新消息列表中的角色名
            old_name = role
            new_role_data = self.roles.pop(old_name)
            new_role_data['side'] = side_var.get()
            new_role_data['avatar_color'] = color_var.get()
            self.roles[new_name] = new_role_data

            # 更新消息列表中的角色名
            self.messages = [(new_name if r == old_name else r, t) for r, t in self.messages]

            # 更新下拉框
            self.update_role_combos()
            self.save_custom_roles()

            self.role_var.set(new_name)
            self.sender_var.set(new_name)
            self.on_role_selected()
            self.update_chat_list()
            self.update_preview()

            messagebox.showinfo("成功", f"角色已更新为「{new_name}」")
            dialog.destroy()

        ttk.Button(dialog, text="保存", command=save_edit, style='Accent.TButton').pack(pady=20)

    def delete_role(self):
        """删除角色"""
        role = self.role_var.get()
        if role == '我':
            messagebox.showwarning("提示", "「我」是默认角色，不能删除")
            return
        if role == '哥哥' and len(self.roles) <= 2:
            messagebox.showwarning("提示", "至少保留一个对方角色")
            return

        if messagebox.askyesno("确认", f"确定要删除角色「{role}」吗？\n相关消息也会被删除。"):
            # 删除角色
            del self.roles[role]

            # 删除相关消息
            self.messages = [(r, t) for r, t in self.messages if r != role]

            # 更新下拉框
            self.update_role_combos()
            self.save_custom_roles()

            # 切换到第一个角色
            first_role = list(self.roles.keys())[0]
            self.role_var.set(first_role)
            self.sender_var.set(first_role)

            self.on_role_selected()
            self.update_chat_list()
            self.update_preview()

            self.status_bar.config(text=f"已删除角色「{role}」")

    def update_role_combos(self):
        """更新所有角色下拉框"""
        role_list = list(self.roles.keys())
        self.role_combo['values'] = role_list
        self.sender_combo['values'] = role_list

    def save_custom_roles(self):
        """保存自定义角色"""
        try:
            # 只保存非默认角色的配置
            custom_roles = {}
            default_roles = ['角色', '我']
            for role, data in self.roles.items():
                if role not in default_roles:
                    custom_roles[role] = data
            with open(self.roles_file, 'wb') as f:
                pickle.dump(custom_roles, f)
        except Exception as e:
            print(f"保存角色失败: {e}")

    def load_custom_roles(self):
        """加载自定义角色"""
        try:
            if os.path.exists(self.roles_file):
                with open(self.roles_file, 'rb') as f:
                    custom_roles = pickle.load(f)
                for role, data in custom_roles.items():
                    if role not in self.roles:
                        self.roles[role] = data
        except Exception as e:
            print(f"加载角色失败: {e}")

    def on_role_selected(self, event=None):
        """当选择角色时，显示当前头像"""
        role = self.role_var.get()
        if role not in self.roles:
            return
        avatar_path = self.roles[role].get('avatar_path')

        if avatar_path and os.path.exists(avatar_path):
            self.role_avatar_label.config(text=f"当前头像：{os.path.basename(avatar_path)}")
            self.preview_role_avatar(avatar_path)
        else:
            self.role_avatar_label.config(text="当前头像：未设置（将使用纯色）")
            self.role_avatar_preview.config(text="⚪")

    def preview_role_avatar(self, path, size=30):
        """预览角色头像"""
        try:
            img = Image.open(path)
            img = img.resize((size, size), Image.Resampling.LANCZOS)
            img = self.make_circular(img)
            photo = ImageTk.PhotoImage(img)
            self.role_avatar_preview.config(image=photo, text="")
            self.role_avatar_preview.image = photo
        except:
            self.role_avatar_preview.config(text="❌")

    def set_role_avatar(self):
        """为当前选中的角色设置头像"""
        role = self.role_var.get()
        filename = filedialog.askopenfilename(
            title=f"为「{role}」选择头像",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.gif *.bmp"), ("所有文件", "*.*")]
        )
        if filename:
            self.roles[role]['avatar_path'] = filename
            self.avatar_cache.clear()
            self.save_role_avatars()
            self.on_role_selected()
            self.update_preview()
            self.status_bar.config(text=f"已为「{role}」设置头像：{os.path.basename(filename)}")

    def clear_role_avatar(self):
        """清除当前角色的头像"""
        role = self.role_var.get()
        self.roles[role]['avatar_path'] = None
        self.avatar_cache.clear()
        self.save_role_avatars()
        self.on_role_selected()
        self.update_preview()
        self.status_bar.config(text=f"已清除「{role}」的头像")

    def save_role_avatars(self):
        """保存角色头像配置"""
        try:
            config = {}
            for role, data in self.roles.items():
                config[role] = data.get('avatar_path')
            with open(self.config_file, 'wb') as f:
                pickle.dump(config, f)
        except Exception as e:
            print(f"保存配置失败: {e}")

    def load_role_avatars(self):
        """加载角色头像配置"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'rb') as f:
                    config = pickle.load(f)
                for role, avatar_path in config.items():
                    if role in self.roles and avatar_path and os.path.exists(avatar_path):
                        self.roles[role]['avatar_path'] = avatar_path
        except Exception as e:
            print(f"加载配置失败: {e}")

    def make_circular(self, img):
        """把方形图片变成圆形"""
        size = min(img.size)
        img = img.resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new('L', (size, size), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, size, size), fill=255)

        result = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        result.paste(img, (0, 0), mask)
        return result

    def create_avatar(self, role, size=40):
        """根据角色创建头像"""
        if role not in self.roles:
            role = '我'
        role_config = self.roles[role]
        avatar_path = role_config.get('avatar_path')

        cache_key = f"{role}_{avatar_path}_{size}"
        if cache_key in self.avatar_cache:
            return self.avatar_cache[cache_key].copy()

        if avatar_path and os.path.exists(avatar_path):
            try:
                avatar = Image.open(avatar_path).resize((size, size), Image.Resampling.LANCZOS)
                avatar = self.make_circular(avatar)
                self.avatar_cache[cache_key] = avatar.copy()
                return avatar
            except:
                pass

        # 纯色头像
        avatar = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(avatar)
        draw.ellipse([(0, 0), (size, size)], fill=role_config.get('avatar_color', '#CCCCCC'))

        self.avatar_cache[cache_key] = avatar.copy()
        return avatar

    def add_message(self):
        """添加消息"""
        role = self.sender_var.get()
        text = self.message_entry.get("1.0", tk.END).strip()

        if not text:
            messagebox.showwarning("提示", "请输入消息内容")
            return

        if role not in self.roles:
            messagebox.showwarning("提示", f"角色 '{role}' 未配置")
            return

        self.messages.append((role, text))
        self.update_chat_list()
        self.message_entry.delete("1.0", tk.END)
        self.update_preview()
        self.status_bar.config(text=f"已添加：{role}: {text[:30]}...")

    def update_chat_list(self):
        """更新对话列表"""
        self.chat_listbox.delete(0, tk.END)
        for role, text in self.messages:
            display_text = text[:50] + "..." if len(text) > 50 else text
            self.chat_listbox.insert(tk.END, f"{role}: {display_text}")

    def create_chat_image(self, messages, width=500, chat_title="角色"):
        """生成聊天截图"""
        if not messages:
            return None

        top_bar_height = 80
        height = top_bar_height + 20 + len(messages) * 95
        img = Image.new('RGB', (width, height), color='#E5E5E5')
        draw = ImageDraw.Draw(img)

        try:
            font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 15)
            name_font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 11)
            time_font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 9)
            title_font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 17)
            status_font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 11)
        except:
            font = ImageFont.load_default()
            name_font = ImageFont.load_default()
            time_font = ImageFont.load_default()
            title_font = ImageFont.load_default()
            status_font = ImageFont.load_default()

        # 顶栏
        status_y = 8
        draw.text((15, status_y), "20:22", fill='#000000', font=status_font)
        draw.text((width - 70, status_y), "5G   88%", fill='#000000', font=status_font)

        nav_y = 35
        nav_height = 44
        draw.text((15, nav_y + 12), "←", fill='#007AFF', font=title_font)

        bbox = draw.textbbox((0, 0), chat_title, font=title_font)
        title_width = bbox[2] - bbox[0]
        title_x = (width - title_width) // 2
        title_y = nav_y + (nav_height - 20) // 2
        draw.text((title_x, title_y), chat_title, fill='#000000', font=title_font)

        draw.text((width - 28, nav_y + 12), "···", fill='#007AFF', font=title_font)

        line_y = nav_y + nav_height
        draw.line([(0, line_y), (width, line_y)], fill='#DDDDDD', width=1)

        # 消息
        y_offset = top_bar_height + 15

        for index, (role, text) in enumerate(messages):
            if role not in self.roles:
                role = '我'
            role_config = self.roles[role]

            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            padding = 12
            bubble_width = text_width + padding * 2
            bubble_height = text_height + padding * 2
            avatar_size = 38
            name_height = 18

            if role_config['side'] == 'right':
                name_x = width - bubble_width - avatar_size - 12
                name_y = y_offset
                draw.text((name_x, name_y), role, fill='#666666', font=name_font)

                bubble_y = y_offset + name_height
                bubble_x1 = width - bubble_width - avatar_size - 12
                bubble_y1 = bubble_y
                bubble_x2 = width - avatar_size - 12
                bubble_y2 = bubble_y + bubble_height

                fill_color = '#95EC69'
                text_x = bubble_x1 + padding
                text_y = bubble_y1 + padding

                avatar = self.create_avatar(role, size=avatar_size)
                img.paste(avatar, (width - avatar_size - 5, bubble_y + 5), avatar)
            else:
                name_x = avatar_size + 12
                name_y = y_offset
                draw.text((name_x, name_y), role, fill='#666666', font=name_font)

                bubble_y = y_offset + name_height
                bubble_x1 = avatar_size + 12
                bubble_y1 = bubble_y
                bubble_x2 = avatar_size + 12 + bubble_width
                bubble_y2 = bubble_y + bubble_height

                fill_color = '#FFFFFF'
                text_x = bubble_x1 + padding
                text_y = bubble_y1 + padding

                avatar = self.create_avatar(role, size=avatar_size)
                img.paste(avatar, (5, bubble_y + 5), avatar)

            draw.rounded_rectangle([bubble_x1, bubble_y1, bubble_x2, bubble_y2],
                                   fill=fill_color, radius=12)
            draw.text((text_x, text_y), text, fill='#000000', font=font)

            hour = 20 + (index * 3) // 60
            minute = 20 + (index * 3) % 60
            if minute >= 60:
                hour += 1
                minute -= 60
            if hour >= 24:
                hour = 23
                minute = 59
            current_time = f"{hour:02d}:{minute:02d}"

            if role_config['side'] == 'right':
                time_x = bubble_x2 - 30
            else:
                time_x = bubble_x1 + bubble_width - 30
            time_y = bubble_y2 + 3
            draw.text((time_x, time_y), current_time, fill='#999999', font=time_font)

            y_offset += name_height + bubble_height + 25

        return img

    def update_preview(self):
        """更新预览"""
        self.preview_canvas.delete("all")

        if not self.messages:
            self.preview_canvas.create_text(250, 250,
                                            text="暂无消息\n\n💡 使用说明：\n1. 可以「新建角色」添加自定义角色\n2. 选择发送者\n3. 输入消息内容\n4. 点击添加消息",
                                            fill='#666666', font=('微软雅黑', 11))
            return

        chat_title = self.chat_title_var.get().strip()
        if not chat_title:
            chat_title = "聊天"

        img = self.create_chat_image(self.messages, chat_title=chat_title)
        if img:
            preview_img = img.copy()
            preview_img.thumbnail((480, 680))
            photo = ImageTk.PhotoImage(preview_img)
            self.preview_canvas.create_image(250, 250, image=photo, anchor=tk.CENTER)
            self.preview_canvas.image = photo
            self.preview_canvas.configure(scrollregion=self.preview_canvas.bbox("all"))

    def delete_last(self):
        if self.messages:
            self.messages.pop()
            self.update_chat_list()
            self.update_preview()
            self.status_bar.config(text="已删除最后一条消息")

    def clear_all(self):
        if messagebox.askyesno("确认", "确定要清空所有消息吗？"):
            self.messages.clear()
            self.update_chat_list()
            self.update_preview()
            self.status_bar.config(text="已清空所有消息")

    def save_project(self):
        if not self.messages:
            messagebox.showwarning("提示", "没有消息可保存")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".chat",
            filetypes=[("聊天项目", "*.chat")],
            initialfile="story.chat"
        )

        if filename:
            try:
                project_data = {
                    'messages': self.messages,
                    'chat_title': self.chat_title_var.get()
                }
                with open(filename, 'wb') as f:
                    pickle.dump(project_data, f)
                messagebox.showinfo("成功", f"已保存：{filename}")
                self.status_bar.config(text=f"已保存：{filename}")
            except Exception as e:
                messagebox.showerror("错误", f"保存失败：{e}")

    def load_project(self):
        filename = filedialog.askopenfilename(filetypes=[("聊天项目", "*.chat")])

        if filename:
            try:
                with open(filename, 'rb') as f:
                    project_data = pickle.load(f)

                if isinstance(project_data, dict):
                    self.messages = project_data.get('messages', [])
                    chat_title = project_data.get('chat_title', '角色')
                    self.chat_title_var.set(chat_title)
                else:
                    self.messages = project_data

                self.update_chat_list()
                self.update_preview()
                messagebox.showinfo("成功", f"加载了 {len(self.messages)} 条消息")
                self.status_bar.config(text=f"已加载：{filename}")
            except Exception as e:
                messagebox.showerror("错误", f"加载失败：{e}")

    def export_image(self):
        if not self.messages:
            messagebox.showwarning("提示", "没有消息可以导出")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG图片", "*.png")],
            initialfile="chat_screenshot.png"
        )

        if filename:
            try:
                chat_title = self.chat_title_var.get().strip()
                if not chat_title:
                    chat_title = "聊天"
                img = self.create_chat_image(self.messages, chat_title=chat_title)
                img.save(filename)
                messagebox.showinfo("成功", f"图片已保存到：{filename}")
                self.status_bar.config(text=f"已导出：{filename}")
            except Exception as e:
                messagebox.showerror("错误", f"保存失败：{e}")


# 运行程序
if __name__ == '__main__':
    root = tk.Tk()
    style = ttk.Style()
    style.configure('Accent.TButton', font=('微软雅黑', 10))
    app = ChatGenerator(root)
    root.mainloop()