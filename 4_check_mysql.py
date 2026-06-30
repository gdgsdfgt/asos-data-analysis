# _*_coding : utf-8 _*_
# @Time : 2026/5/7 9:59
# @Author :玉面手雷王
# @File : 4_check_mysql.py
# @Project : 毕业设计

#验证是否导入至数据库
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine('mysql+pymysql://root:123456@localhost:3306/asos_dresses?charset=utf8mb4')

# 查询总数
result = pd.read_sql("SELECT COUNT(*) as count FROM products", engine)
print(f"总数据量: {result['count'].iloc[0]:,}")

# 查询各分类数量
category_counts = pd.read_sql("SELECT category, COUNT(*) as count FROM products GROUP BY category", engine)
print("\n各分类产品数量:")
print(category_counts)

# 查询品牌Top5
brand_top = pd.read_sql("SELECT brand, COUNT(*) as count FROM products GROUP BY brand ORDER BY count DESC LIMIT 5", engine)
print("\n品牌数量Top5:")
print(brand_top)