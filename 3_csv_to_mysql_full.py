# _*_coding : utf-8 _*_
# @Time : 2026/5/7 9:43
# @Author :玉面手雷王
# @File : 3_csv_to_mysql_full.py
# @Project : 毕业设计

"""
全量数据导入MySQL脚本
57600条连衣裙数据导入 asos_dresses 数据库
"""
import pandas as pd
from sqlalchemy import create_engine, text

# 配置信息（已填写你的密码）
MYSQL_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '123456',
    'database': 'asos_dresses'
}


def create_database_and_table():
    """创建数据库和数据表"""
    # 先连接默认数据库创建数据库
    engine_root = create_engine(
        f"mysql+pymysql://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}")

    with engine_root.connect() as conn:
        conn.execute(text(
            f"CREATE DATABASE IF NOT EXISTS {MYSQL_CONFIG['database']} DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
        conn.commit()
        print(f"数据库 {MYSQL_CONFIG['database']} 已创建")

    # 连接目标数据库
    engine = create_engine(
        f"mysql+pymysql://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}/{MYSQL_CONFIG['database']}?charset=utf8mb4")

    # 创建数据表
    create_table_sql = """
                       CREATE TABLE IF NOT EXISTS products \
                       ( \
                           id \
                           INT \
                           AUTO_INCREMENT \
                           PRIMARY \
                           KEY \
                           COMMENT \
                           '自增主键', \
                           product_id \
                           VARCHAR \
                       ( \
                           50 \
                       ) NOT NULL COMMENT '产品ID',
                           name TEXT COMMENT '产品名称',
                           brand VARCHAR \
                       ( \
                           100 \
                       ) COMMENT '品牌',
                           category VARCHAR \
                       ( \
                           100 \
                       ) COMMENT '类别',
                           color VARCHAR \
                       ( \
                           50 \
                       ) COMMENT '颜色',
                           original_price DECIMAL \
                       ( \
                           10, \
                           2 \
                       ) COMMENT '原价',
                           current_price DECIMAL \
                       ( \
                           10, \
                           2 \
                       ) COMMENT '现价',
                           discount_percent INT COMMENT '折扣百分比',
                           length VARCHAR \
                       ( \
                           50 \
                       ) COMMENT '长度',
                           neckline VARCHAR \
                       ( \
                           50 \
                       ) COMMENT '领型',
                           sleeve_length VARCHAR \
                       ( \
                           50 \
                       ) COMMENT '袖长',
                           material VARCHAR \
                       ( \
                           50 \
                       ) COMMENT '材质',
                           pattern VARCHAR \
                       ( \
                           50 \
                       ) COMMENT '图案',
                           rating DECIMAL \
                       ( \
                           3, \
                           1 \
                       ) COMMENT '评分',
                           review_count INT COMMENT '评论数',
                           monthly_sales INT COMMENT '月销量',
                           is_new BOOLEAN COMMENT '是否新品',
                           is_bestseller BOOLEAN COMMENT '是否畅销品',
                           sustainable BOOLEAN COMMENT '是否可持续',
                           size_range VARCHAR \
                       ( \
                           50 \
                       ) COMMENT '尺码范围',
                           free_returns BOOLEAN COMMENT '是否免费退货',
                           next_day_delivery BOOLEAN COMMENT '是否次日达',
                           free_shipping BOOLEAN COMMENT '是否包邮',
                           listing_date DATE COMMENT '上架日期',
                           scraped_date DATE COMMENT '采集日期',
                           url TEXT COMMENT '产品链接',
                           data_source VARCHAR \
                       ( \
                           50 \
                       ) COMMENT '数据来源',
                           monthly_revenue DECIMAL \
                       ( \
                           15, \
                           2 \
                       ) COMMENT '月销售额',
                           price_bin VARCHAR \
                       ( \
                           20 \
                       ) COMMENT '价格分桶',
                           discount_bin VARCHAR \
                       ( \
                           20 \
                       ) COMMENT '折扣分桶',
                           rating_bin VARCHAR \
                       ( \
                           20 \
                       ) COMMENT '评分等级',
                           created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
                           INDEX idx_product_id \
                       ( \
                           product_id \
                       ),
                           INDEX idx_brand \
                       ( \
                           brand \
                       ),
                           INDEX idx_category \
                       ( \
                           category \
                       ),
                           INDEX idx_current_price \
                       ( \
                           current_price \
                       ),
                           INDEX idx_rating \
                       ( \
                           rating \
                       ),
                           INDEX idx_monthly_sales \
                       ( \
                           monthly_sales \
                       )
                           ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE =utf8mb4_unicode_ci COMMENT='ASOS连衣裙产品表' \
                       """

    with engine.connect() as conn:
        conn.execute(text(create_table_sql))
        conn.commit()
        print("数据表 products 已创建")

    return engine


def import_data():
    """导入CSV数据到MySQL"""
    print("读取CSV文件...")
    df = pd.read_csv('asos_full_dresses.csv')
    print(f"读取完成，共 {len(df):,} 条数据")

    # 创建数据库和表
    engine = create_database_and_table()

    # 分批导入，避免内存问题
    batch_size = 5000
    total = len(df)

    for start in range(0, total, batch_size):
        end = min(start + batch_size, total)
        batch_df = df.iloc[start:end]
        batch_df.to_sql('products', engine, if_exists='append', index=False)
        print(f"已导入 {end}/{total} 条数据")

    print(f"\n导入完成！共 {total:,} 条数据导入到 {MYSQL_CONFIG['database']}.products")

    # 验证
    result = pd.read_sql("SELECT COUNT(*) as count FROM products", engine)
    print(f"验证：数据库中共有 {result['count'].iloc[0]:,} 条数据")


if __name__ == "__main__":
    import_data()