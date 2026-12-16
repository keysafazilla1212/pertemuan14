import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
import datetime
import os

# ================= DATABASE SETUP =================
def init_db():
    conn = sqlite3.connect('kasir.db')
    cursor = conn.cursor()
    
    # Tabel Users (Login)
    cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                      (id INTEGER PRIMARY KEY, username TEXT, password TEXT)''')
    
    # Tabel Products
    cursor.execute('''CREATE TABLE IF NOT EXISTS products 
                      (id INTEGER PRIMARY KEY, barcode TEXT, name TEXT, price INTEGER, stock INTEGER)''')
    
    # Tabel Transactions
    cursor.execute('''CREATE TABLE IF NOT EXISTS transactions 
                      (id INTEGER PRIMARY KEY, date TEXT, total INTEGER, discount INTEGER, cash INTEGER, change INTEGER, cashier TEXT)''')
    
    # Tabel Transaction Items
    cursor.execute('''CREATE TABLE IF NOT EXISTS transaction_items 
                      (id INTEGER PRIMARY KEY, trans_id INTEGER, product_name TEXT, qty INTEGER, price INTEGER)''')
    
    # Tabel Inventory Log (Barang Masuk/Keluar)
    cursor.execute('''CREATE TABLE IF NOT EXISTS inventory_log 
                      (id INTEGER PRIMARY KEY, date TEXT, product_name TEXT, type TEXT, qty INTEGER)''')

    # Insert default data jika database kosong
    cursor.execute("SELECT * FROM users")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (username, password) VALUES ('admin', 'admin123')")
        # Sample products
        cursor.execute("INSERT INTO products (barcode, name, price, stock) VALUES ('8991001234567', 'Indomie Goreng', 3500, 100)")
        cursor.execute("INSERT INTO products (barcode, name, price, stock) VALUES ('8991001234568', 'Aqua 600ml', 4000, 50)")
        cursor.execute("INSERT INTO products (barcode, name, price, stock) VALUES ('8991001234569', 'Teh Botol Sosro', 5000, 30)")
        
    conn.commit()
    conn.close()

# ================= LOGIN WINDOW =================
class LoginApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Login Kasir")
        self.root.geometry("300x200")
        self.root.eval('tk::PlaceWindow . center')
        
        tk.Label(root, text="LOGIN KASIR", font=("Arial", 14, "bold")).pack(pady=10)
        
        tk.Label(root, text="Username:").pack()
        self.entry_user = tk.Entry(root)
        self.entry_user.pack()
        
        tk.Label(root, text="Password:").pack()
        self.entry_pass = tk.Entry(root, show="*")
        self.entry_pass.pack()
        
        tk.Button(root, text="Login", command=self.check_login, bg="blue", fg="white").pack(pady=10)

    def check_login(self):
        conn = sqlite3.connect('kasir.db')
        cursor = conn.cursor()
        user = self.entry_user.get()
        pwd = self.entry_pass.get()
        
        cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (user, pwd))
        if cursor.fetchone():
            self.root.destroy()
            MainApplication()
        else:
            messagebox.showerror("Error", "Username atau Password salah!")
        conn.close()

# ================= MAIN APPLICATION =================
class MainApplication:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Sistem Kasir Mini Market")
        self.root.geometry("900x600")
        self.current_user = "admin" # Bisa diambil dari session login
        
        # Notebook (Tab Menu)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.tab_kasir = ttk.Frame(self.notebook)
        self.tab_dashboard = ttk.Frame(self.notebook)
        self.tab_inventori = ttk.Frame(self.notebook)
        self.tab_laporan = ttk.Frame(self.notebook)
        
        self.notebook.add(self.tab_kasir, text='Kasir (POS)')
        self.notebook.add(self.tab_dashboard, text='Dashboard')
        self.notebook.add(self.tab_inventori, text='Inventori')
        self.notebook.add(self.tab_laporan, text='Laporan')
        
        self.cart = []
        
        self.setup_kasir()
        self.setup_dashboard()
        self.setup_inventori()
        self.setup_laporan()
        
        self.root.mainloop()

    # --- TAB 1: KASIR ---
    def setup_kasir(self):
        # Frame Scan Barcode
        frame_scan = ttk.LabelFrame(self.tab_kasir, text="Scan / Input Barcode")
        frame_scan.pack(fill='x', padx=10, pady=5)
        
        self.entry_barcode = tk.Entry(frame_scan, font=("Arial", 12), width=30)
        self.entry_barcode.pack(side='left', padx=10, pady=5)
        self.entry_barcode.focus()
        self.entry_barcode.bind('<Return>', self.scan_barcode) # Deteksi Enter dari Scanner
        
        tk.Button(frame_scan, text="Tambah Manual", command=self.scan_barcode).pack(side='left', padx=5)

        # Frame Cart (Keranjang)
        frame_cart = ttk.LabelFrame(self.tab_kasir, text="Keranjang Belanja")
        frame_cart.pack(fill='both', expand=True, padx=10, pady=5)
        
        cols = ('nama', 'harga', 'qty', 'subtotal')
        self.tree_cart = ttk.Treeview(frame_cart, columns=cols, show='headings', height=8)
        for col in cols:
            self.tree_cart.heading(col, text=col.capitalize())
            self.tree_cart.column(col, width=150)
        self.tree_cart.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Frame Pembayaran
        frame_pay = ttk.Frame(self.tab_kasir)
        frame_pay.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(frame_pay, text="Diskon (Rp):").grid(row=0, column=0, sticky='w')
        self.entry_diskon = tk.Entry(frame_pay)
        self.entry_diskon.grid(row=0, column=1, padx=5)
        self.entry_diskon.bind('<KeyRelease>', self.hitung_total)
        
        ttk.Label(frame_pay, text="TOTAL:").grid(row=1, column=0, sticky='w')
        self.label_total = tk.Label(frame_pay, text="Rp 0", font=("Arial", 12, "bold"), fg="red")
        self.label_total.grid(row=1, column=1, sticky='w')
        
        ttk.Label(frame_pay, text="Uang Tunai:").grid(row=2, column=0, sticky='w')
        self.entry_tunai = tk.Entry(frame_pay)
        self.entry_tunai.grid(row=2, column=1, padx=5)
        self.entry_tunai.bind('<KeyRelease>', self.hitung_kembalian)
        
        ttk.Label(frame_pay, text="Kembalian:").grid(row=3, column=0, sticky='w')
        self.label_kembalian = tk.Label(frame_pay, text="Rp 0", font=("Arial", 12, "bold"), fg="green")
        self.label_kembalian.grid(row=3, column=1, sticky='w')
        
        self.btn_bayar = tk.Button(frame_pay, text="BAYAR & CETAK STRUK", bg="green", fg="white", command=self.proses_transaksi)
        self.btn_bayar.grid(row=4, column=0, columnspan=2, pady=10, sticky='ew')

    def scan_barcode(self, event=None):
        barcode = self.entry_barcode.get().strip()
        if not barcode: return
        
        conn = sqlite3.connect('kasir.db')
        cursor = conn.cursor()
        cursor.execute("SELECT name, price, stock FROM products WHERE barcode=?", (barcode,))
        item = cursor.fetchone()
        conn.close()
        
        if item:
            name, price, stock = item
            if stock > 0:
                # Cek apakah sudah ada di cart
                found = False
                for i in self.cart:
                    if i['nama'] == name:
                        i['qty'] += 1
                        found = True
                        break
                if not found:
                    self.cart.append({'nama': name, 'harga': price, 'qty': 1})
                self.update_cart_view()
                self.hitung_total()
            else:
                messagebox.showwarning("Stok Habis", f"Stok {name} habis!")
        else:
            messagebox.showerror("Error", "Barcode tidak ditemukan!")
            
        self.entry_barcode.delete(0, tk.END)
        self.entry_barcode.focus()

    def update_cart_view(self):
        for i in self.tree_cart.get_children():
            self.tree_cart.delete(i)
        for item in self.cart:
            subtotal = item['harga'] * item['qty']
            self.tree_cart.insert('', 'end', values=(item['nama'], item['harga'], item['qty'], subtotal))

    def hitung_total(self, event=None):
        subtotal_all = sum(i['harga'] * i['qty'] for i in self.cart)
        diskon = int(self.entry_diskon.get() or 0)
        total_akhir = subtotal_all - diskon
        self.label_total.config(text=f"Rp {total_akhir:,}")
        self.hitung_kembalian()

    def hitung_kembalian(self, event=None):
        try:
            total_text = self.label_total.cget('text').replace('Rp ', '').replace(',', '')
            total = int(total_text)
            tunai = int(self.entry_tunai.get() or 0)
            kembali = tunai - total
            self.label_kembalian.config(text=f"Rp {kembali:,}")
        except ValueError:
            self.label_kembalian.config(text="Rp 0")

    def proses_transaksi(self):
        if not self.cart:
            messagebox.showwarning("Peringatan", "Keranjang kosong!")
            return
            
        total_text = self.label_total.cget('text').replace('Rp ', '').replace(',', '')
        total = int(total_text)
        tunai = int(self.entry_tunai.get() or 0)
        
        if tunai < total:
            messagebox.showerror("Error", "Uang tunai kurang!")
            return
            
        diskon = int(self.entry_diskon.get() or 0)
        kembali = tunai - total
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        conn = sqlite3.connect('kasir.db')
        cursor = conn.cursor()
        
        # Simpan Transaksi
        cursor.execute("INSERT INTO transactions (date, total, discount, cash, change, cashier) VALUES (?, ?, ?, ?, ?, ?)",
                       (now, total, diskon, tunai, kembali, self.current_user))
        trans_id = cursor.lastrowid
        
        # Simpan Item & Kurangi Stok
        for item in self.cart:
            cursor.execute("INSERT INTO transaction_items (trans_id, product_name, qty, price) VALUES (?, ?, ?, ?)",
                           (trans_id, item['nama'], item['qty'], item['harga']))
            cursor.execute("UPDATE products SET stock = stock - ? WHERE name = ?", (item['qty'], item['nama']))
            
        conn.commit()
        conn.close()
        
        self.cetak_struk(now, total, diskon, tunai, kembali)
        
        # Reset
        self.cart = []
        self.update_cart_view()
        self.entry_diskon.delete(0, tk.END)
        self.entry_tunai.delete(0, tk.END)
        self.hitung_total()
        messagebox.showinfo("Sukses", "Transaksi berhasil!")

    def cetak_struk(self, date, total, diskon, tunai, kembali):
        struk = f"""
        =========================
           TOKO SERBA ADA
        =========================
        Tanggal: {date}
        Kasir  : {self.current_user}
        -------------------------
        """
        for item in self.cart:
            struk += f"{item['nama']}\n  {item['qty']} x {item['harga']} = {item['qty']*item['harga']}\n"
            
        struk += f"""-------------------------
        Subtotal : Rp {total + diskon:,}
        Diskon   : Rp {diskon:,}
        TOTAL    : Rp {total:,}
        Tunai    : Rp {tunai:,}
        Kembali  : Rp {kembali:,}
        =========================
        Terima Kasih
        """
        
        with open("struk_terakhir.txt", "w") as f:
            f.write(struk)
        messagebox.showinfo("Cetak Struk", "Struk berhasil disimpan di 'struk_terakhir.txt'\n(Silakan print file tersebut)")

    # --- TAB 2: DASHBOARD ---
    def setup_dashboard(self):
        ttk.Label(self.tab_dashboard, text="DASHBOARD & BARANG TERLARIS", font=("Arial", 14, "bold")).pack(pady=10)
        
        btn_refresh = tk.Button(self.tab_dashboard, text="Refresh Data", command=self.refresh_dashboard)
        btn_refresh.pack(pady=5)
        
        cols = ('rank', 'nama', 'total_terjual')
        self.tree_dash = ttk.Treeview(self.tab_dashboard, columns=cols, show='headings', height=10)
        self.tree_dash.heading('rank', text='Peringkat')
        self.tree_dash.heading('nama', text='Nama Barang')
        self.tree_dash.heading('total_terjual', text='Jumlah Terjual')
        self.tree_dash.pack(fill='both', expand=True, padx=20, pady=10)
        
        self.refresh_dashboard()

    def refresh_dashboard(self):
        for i in self.tree_dash.get_children():
            self.tree_dash.delete(i)
            
        conn = sqlite3.connect('kasir.db')
        cursor = conn.cursor()
        # Query barang terlaris
        cursor.execute('''SELECT product_name, SUM(qty) as total 
                          FROM transaction_items 
                          GROUP BY product_name 
                          ORDER BY total DESC LIMIT 5''')
        rows = cursor.fetchall()
        conn.close()
        
        for idx, row in enumerate(rows, 1):
            self.tree_dash.insert('', 'end', values=(idx, row[0], row[1]))

    # --- TAB 3: INVENTORI ---
    def setup_inventori(self):
        ttk.Label(self.tab_inventori, text="MANAJEMEN INVENTORI", font=("Arial", 14, "bold")).pack(pady=10)
        
        frame_btn = ttk.Frame(self.tab_inventori)
        frame_btn.pack(pady=5)
        tk.Button(frame_btn, text="Tambah Barang Baru", command=self.tambah_barang).pack(side='left', padx=5)
        tk.Button(frame_btn, text="Barang Masuk (Restock)", command=self.barang_masuk).pack(side='left', padx=5)
        tk.Button(frame_btn, text="Barang Keluar (Rusak/Hilang)", command=self.barang_keluar).pack(side='left', padx=5)
        
        cols = ('barcode', 'nama', 'harga', 'stok')
        self.tree_inv = ttk.Treeview(self.tab_inventori, columns=cols, show='headings', height=15)
        for col in cols:
            self.tree_inv.heading(col, text=col.capitalize())
            self.tree_inv.column(col, width=150)
        self.tree_inv.pack(fill='both', expand=True, padx=20, pady=10)
        
        self.refresh_inventori()

    def refresh_inventori(self):
        for i in self.tree_inv.get_children():
            self.tree_inv.delete(i)
        conn = sqlite3.connect('kasir.db')
        cursor = conn.cursor()
        cursor.execute("SELECT barcode, name, price, stock FROM products")
        for row in cursor.fetchall():
            self.tree_inv.insert('', 'end', values=row)
        conn.close()

    def tambah_barang(self):
        barcode = simpledialog.askstring("Input", "Masukkan Barcode:")
        if not barcode: return
        nama = simpledialog.askstring("Input", "Masukkan Nama Barang:")
        harga = simpledialog.askinteger("Input", "Masukkan Harga:")
        stok = simpledialog.askinteger("Input", "Masukkan Stok Awal:")
        
        conn = sqlite3.connect('kasir.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO products (barcode, name, price, stock) VALUES (?, ?, ?, ?)", (barcode, nama, harga, stok))
        conn.commit()
        conn.close()
        self.refresh_inventori()

    def barang_masuk(self):
        selected = self.tree_inv.selection()
        if not selected:
            messagebox.showwarning("Peringatan", "Pilih barang di tabel!")
            return
        nama = self.tree_inv.item(selected[0])['values'][1]
        qty = simpledialog.askinteger("Restock", f"Jumlah barang masuk untuk {nama}:")
        if qty:
            conn = sqlite3.connect('kasir.db')
            cursor = conn.cursor()
            cursor.execute("UPDATE products SET stock = stock + ? WHERE name = ?", (qty, nama))
            cursor.execute("INSERT INTO inventory_log (date, product_name, type, qty) VALUES (?, ?, 'MASUK', ?)",
                           (datetime.datetime.now(), nama, qty))
            conn.commit()
            conn.close()
            self.refresh_inventori()

    def barang_keluar(self):
        selected = self.tree_inv.selection()
        if not selected:
            messagebox.showwarning("Peringatan", "Pilih barang di tabel!")
            return
        nama = self.tree_inv.item(selected[0])['values'][1]
        stok = self.tree_inv.item(selected[0])['values'][3]
        qty = simpledialog.askinteger("Barang Keluar", f"Jumlah barang keluar (Rusak/Hilang) untuk {nama}:\n(Stok saat ini: {stok})")
        if qty and qty <= stok:
            conn = sqlite3.connect('kasir.db')
            cursor = conn.cursor()
            cursor.execute("UPDATE products SET stock = stock - ? WHERE name = ?", (qty, nama))
            cursor.execute("INSERT INTO inventory_log (date, product_name, type, qty) VALUES (?, ?, 'KELUAR', ?)",
                           (datetime.datetime.now(), nama, qty))
            conn.commit()
            conn.close()
            self.refresh_inventori()
        elif qty and qty > stok:
            messagebox.showerror("Error", "Jumlah melebihi stok!")

    # --- TAB 4: LAPORAN ---
    def setup_laporan(self):
        ttk.Label(self.tab_laporan, text="LAPORAN PENJUALAN", font=("Arial", 14, "bold")).pack(pady=10)
        
        cols = ('tanggal', 'total', 'diskon', 'tunai', 'kembalian', 'kasir')
        self.tree_laporan = ttk.Treeview(self.tab_laporan, columns=cols, show='headings', height=15)
        for col in cols:
            self.tree_laporan.heading(col, text=col.capitalize())
            self.tree_laporan.column(col, width=120)
        self.tree_laporan.pack(fill='both', expand=True, padx=20, pady=10)
        
        self.refresh_laporan()

    def refresh_laporan(self):
        for i in self.tree_laporan.get_children():
            self.tree_laporan.delete(i)
        conn = sqlite3.connect('kasir.db')
        cursor = conn.cursor()
        cursor.execute("SELECT date, total, discount, cash, change, cashier FROM transactions ORDER BY date DESC")
        for row in cursor.fetchall():
            self.tree_laporan.insert('', 'end', values=row)
        conn.close()

# ================= RUN APP =================
if __name__ == "__main__":
    init_db()
    login_root = tk.Tk()
    login_root.withdraw() # Hide main root temporarily
    app = LoginApp(login_root)