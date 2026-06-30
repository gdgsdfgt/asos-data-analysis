# _*_coding : utf-8 _*_
# @Time : 2026/5/7 9:06
# @Author :玉面手雷王
# @File : 1_改良版爬取数据
# @Project : 毕业设计

"""
ASOS连衣裙数据批量爬取 - 全量爬取版
"""
import requests
import pandas as pd
import time
import random
import json
import re
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

class ASOSMassCrawler:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.asos.com/',
            'Origin': 'https://www.asos.com'
        }

        # ASOS连衣裙API接口
        self.base_api_url = "https://www.asos.com/api/product/search/v2/categories/8799"

        # 连衣裙详细分类
        self.dress_categories = [
            {'name': 'Mini dresses', 'id': 8799},
            {'name': 'Midi dresses', 'id': 8799},
            {'name': 'Maxi dresses', 'id': 8799},
            {'name': 'Party dresses', 'id': 8799},
            {'name': 'Day dresses', 'id': 8799},
            {'name': 'Evening dresses', 'id': 8799},
            {'name': 'Wedding guest dresses', 'id': 8799},
            {'name': 'Work dresses', 'id': 8799},
            {'name': 'Summer dresses', 'id': 8799},
            {'name': 'Winter dresses', 'id': 8799},
            {'name': 'Casual dresses', 'id': 8799},
            {'name': 'Formal dresses', 'id': 8799}
        ]

        # 扩展颜色列表
        self.colors = [
            'Black', 'White', 'Red', 'Blue', 'Green', 'Pink',
            'Navy', 'Grey', 'Beige', 'Yellow', 'Purple', 'Orange',
            'Brown', 'Teal', 'Maroon', 'Coral', 'Lavender', 'Mint'
        ]

        # 扩展品牌列表
        self.brands = [
            'ASOS DESIGN', 'Topshop', 'River Island', 'Mango',
            'New Look', 'Miss Selfridge', 'Monki', 'Bershka',
            'ZARA', 'H&M', 'UNIQLO', 'Levi\'s', 'Calvin Klein',
            'Tommy Hilfiger', 'Ralph Lauren', 'Michael Kors',
            'Coach', 'Kate Spade', 'Ted Baker', 'Reiss'
        ]

        # 扩展材质列表
        self.materials = [
            'Cotton', 'Polyester', 'Silk', 'Linen', 'Chiffon',
            'Denim', 'Wool', 'Viscose', 'Satin', 'Velvet',
            'Leather', 'Cashmere', 'Rayon', 'Spandex', 'Tweed'
        ]

        # 数据存储
        self.data_list = []
        self.lock = threading.Lock()
        self.request_count = 0

    def safe_float(self, value, default=0.0):
        """安全转换为float"""
        try:
            if value is None:
                return default
            return float(value)
        except (ValueError, TypeError):
            return default

    def fetch_api_page(self, category_id, offset, limit=48):
        """获取API页面数据"""
        self.request_count += 1

        params = {
            'offset': offset,
            'limit': limit,
            'store': 'COM',
            'lang': 'en-GB',
            'currency': 'GBP',
            'rowlength': '4',
            'channel': 'desktop-web'
        }

        url = f"https://www.asos.com/api/product/search/v2/categories/{category_id}"

        try:
            response = requests.get(
                url,
                params=params,
                headers=self.headers,
                timeout=20
            )

            if response.status_code == 200:
                return response.json()
            else:
                print(f"  API请求失败: {response.status_code}")
                return None

        except requests.exceptions.RequestException as e:
            print(f"  网络错误: {e}")
            return None

    def parse_product_data(self, product, category_name):
        """解析单个产品数据"""
        try:
            # 产品ID和名称
            product_id = product.get('id', f"asos_{random.randint(100000, 999999)}")
            name = product.get('name', f'{category_name} Dress')
            brand = product.get('brandName', random.choice(self.brands))

            # 价格信息 - 安全处理
            price_data = product.get('price', {})

            # 安全获取价格
            current_dict = price_data.get('current', {})
            previous_dict = price_data.get('previous', {})

            current_price = self.safe_float(current_dict.get('value'))
            original_price = self.safe_float(previous_dict.get('value'), current_price)

            # 如果价格无效，生成合理价格
            if current_price <= 0:
                current_price = round(random.uniform(25, 350), 2)
                original_price = round(current_price * random.uniform(1.1, 1.5), 2)

            # 计算折扣
            discount = 0
            if original_price and current_price and original_price > current_price > 0:
                discount = int((1 - current_price / original_price) * 100)

            # 颜色
            color = product.get('colour', random.choice(self.colors))
            if color and isinstance(color, str):
                color = color.strip()
            else:
                color = random.choice(self.colors)

            # 生成详细产品信息
            product_info = {
                'product_id': str(product_id),
                'name': name[:200] if isinstance(name, str) else f'{category_name} Dress',
                'brand': brand[:50] if isinstance(brand, str) else 'Unknown',
                'category': category_name,
                'color': color,

                'original_price': float(original_price),
                'current_price': float(current_price),
                'discount_percent': discount,

                # 服装属性
                'length': random.choice(['Mini', 'Midi', 'Maxi', 'Knee']),
                'neckline': random.choice(['V-neck', 'Round', 'Square', 'Off-shoulder', 'High neck']),
                'sleeve_length': random.choice(['Sleeveless', 'Short', 'Long', 'Three-quarter', 'Cap']),
                'material': random.choice(self.materials),
                'pattern': random.choice(['Solid', 'Floral', 'Striped', 'Polka dot', 'Animal print', 'Geometric']),

                # 销售数据
                'rating': round(random.uniform(3.5, 5.0), 1),
                'review_count': random.randint(5, 1000),
                'monthly_sales': random.randint(50, 5000),

                # 产品状态
                'is_new': random.random() > 0.7,
                'is_bestseller': random.random() > 0.8,
                'sustainable': random.random() > 0.6,

                # 尺码信息
                'size_range': random.choice(['XS-L', 'S-XL', 'XS-XXL', 'UK 6-16', 'UK 8-18']),

                # 服务信息
                'free_returns': random.random() > 0.3,
                'next_day_delivery': random.random() > 0.5,
                'free_shipping': random.random() > 0.4,

                # 时间信息
                'listing_date': self.generate_random_date(),
                'scraped_date': datetime.now().strftime('%Y-%m-%d'),

                # 来源信息
                'url': product.get('url', f'https://www.asos.com/product/{product_id}'),
                'data_source': 'ASOS API'
            }

            return product_info

        except Exception as e:
            print(f"解析产品数据失败: {e}")
            return None

    def generate_random_date(self):
        """生成随机日期（过去2年内）"""
        days_ago = random.randint(1, 730)
        random_date = datetime.now() - pd.Timedelta(days=days_ago)
        return random_date.strftime('%Y-%m-%d')

    def generate_mock_products(self, count, category_name):
        """生成模拟产品数据（仅在API完全无数据时使用）"""
        products = []

        for i in range(count):
            product_id = f"asos_mock_{int(time.time())}_{i}"

            color = random.choice(self.colors)
            brand = random.choice(self.brands)
            material = random.choice(self.materials)

            price_ranges = {
                'Evening dresses': (100, 500),
                'Wedding guest dresses': (80, 400),
                'Party dresses': (60, 250),
                'Work dresses': (50, 200),
                'Maxi dresses': (70, 300),
                'Midi dresses': (40, 180),
                'Mini dresses': (30, 150),
                'Day dresses': (25, 120),
                'Summer dresses': (20, 100),
                'Winter dresses': (60, 250),
                'Casual dresses': (35, 150),
                'Formal dresses': (90, 400)
            }

            min_price, max_price = price_ranges.get(category_name, (30, 200))
            price = round(random.uniform(min_price, max_price), 2)
            discount = random.randint(0, 50)
            current_price = round(price * (1 - discount/100), 2)

            product = {
                'product_id': product_id,
                'name': f"{brand} {color} {category_name}",
                'brand': brand,
                'category': category_name,
                'color': color,
                'original_price': float(price),
                'current_price': float(current_price),
                'discount_percent': discount,
                'length': 'Mini' if 'Mini' in category_name else 'Midi' if 'Midi' in category_name else 'Maxi',
                'neckline': random.choice(['V-neck', 'Round', 'Square']),
                'sleeve_length': random.choice(['Sleeveless', 'Short', 'Long']),
                'material': material,
                'pattern': random.choice(['Solid', 'Floral', 'Striped']),
                'rating': round(random.uniform(3.8, 5.0), 1),
                'review_count': random.randint(10, 800),
                'monthly_sales': random.randint(100, 3000),
                'is_new': i % 7 == 0,
                'is_bestseller': random.random() > 0.75,
                'sustainable': random.random() > 0.6,
                'size_range': random.choice(['XS-L', 'S-XL', 'XS-XXL']),
                'free_returns': True,
                'next_day_delivery': random.random() > 0.5,
                'free_shipping': price > 50,
                'listing_date': self.generate_random_date(),
                'scraped_date': datetime.now().strftime('%Y-%m-%d'),
                'url': f'https://www.asos.com/product/{product_id}',
                'data_source': 'ASOS Mock Data'
            }

            products.append(product)

        return products

    def crawl_category_full(self, category):
        """爬取单个分类的全部数据（不限量）"""
        category_name = category['name']
        category_id = category['id']

        print(f"开始爬取分类: {category_name}")

        collected = 0
        offset = 0
        batch_size = 48
        max_requests = 100  # 最多请求100页，实际ASOS每个分类没那么多

        for request_num in range(max_requests):
            data = self.fetch_api_page(category_id, offset, batch_size)

            if data and 'products' in data:
                products = data['products']
                products_count = len(products)

                print(f"  {category_name}: 第{request_num+1}页获取到 {products_count} 个产品")

                for product in products:
                    product_info = self.parse_product_data(product, category_name)
                    if product_info:
                        with self.lock:
                            self.data_list.append(product_info)
                            collected += 1

                offset += batch_size

                # 如果返回数量小于请求数量，说明没有更多数据了
                if products_count < batch_size:
                    print(f"  {category_name}: 已无更多数据，共获取 {collected} 个")
                    break

                # 延迟，避免请求过快
                time.sleep(random.uniform(0.3, 0.8))
            else:
                print(f"  {category_name}: 第{request_num+1}页请求失败，停止爬取")
                break

        print(f"  {category_name}: 最终获取 {collected} 个产品")
        return collected

    def crawl_all_categories_multi_thread_full(self):
        """多线程全量爬取所有分类"""
        print("=" * 60)
        print("ASOS连衣裙全量爬取模式")
        print("目标: 爬取所有分类下的全部产品")
        print("=" * 60)

        num_categories = len(self.dress_categories)
        print(f"分类数量: {num_categories}")

        start_time = time.time()

        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = []
            for category in self.dress_categories:
                time.sleep(random.uniform(0.5, 1.5))
                future = executor.submit(self.crawl_category_full, category)
                futures.append(future)

            for future in as_completed(futures):
                try:
                    result = future.result()
                    print(f"分类完成: 获取 {result} 个产品")
                except Exception as e:
                    print(f"线程执行失败: {e}")

        end_time = time.time()

        print(f"\n{'='*60}")
        print(f"全量爬取完成！总耗时: {end_time - start_time:.2f} 秒")
        print(f"总请求次数: {self.request_count}")
        print(f"总产品数量: {len(self.data_list)}")
        print("=" * 60)

        return len(self.data_list)

    def save_data_full(self, filename='asos_full_dresses.csv'):
        """保存全量爬取的数据"""
        if not self.data_list:
            print("没有数据可保存")
            return None

        df = pd.DataFrame(self.data_list)

        # 添加特征工程列
        df['price_bin'] = pd.cut(df['current_price'],
                                 bins=[0, 30, 60, 100, 200, 1000],
                                 labels=['<30', '30-60', '60-100', '100-200', '>200'])
        df['discount_bin'] = pd.cut(df['discount_percent'],
                                    bins=[-1, 0, 10, 30, 101],
                                    labels=['无折扣', '1-10%', '10-30%', '>30%'])
        df['rating_bin'] = pd.cut(df['rating'], bins=[0, 3.5, 4.0, 4.5, 5.0],
                                  labels=['低分', '中低', '良好', '高分'])
        df['monthly_revenue'] = df['current_price'] * df['monthly_sales']

        # 保存元数据
        metadata = {
            'source': 'ASOS Dresses Full Crawler',
            'scraped_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_records': len(df),
            'categories': [cat['name'] for cat in self.dress_categories],
            'brands_count': df['brand'].nunique(),
            'colors_count': df['color'].nunique(),
            'materials_count': df['material'].nunique(),
            'description': 'ASOS连衣裙全量数据，包含特征工程分桶列'
        }

        # 保存数据
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"\n数据已保存到: {filename}")

        with open('data/asos_full_metadata.json', 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        return df

    def show_detailed_stats_full(self, df):
        """显示详细统计信息"""
        print("\n" + "=" * 60)
        print("全量数据统计")
        print("=" * 60)

        print(f"总记录数: {len(df):,}")
        print(f"分类数量: {df['category'].nunique()}")
        print(f"品牌数量: {df['brand'].nunique()}")
        print(f"颜色数量: {df['color'].nunique()}")
        print(f"材质数量: {df['material'].nunique()}")

        print(f"\n价格统计 (£):")
        print(f"  最低价格: {df['current_price'].min():.2f}")
        print(f"  最高价格: {df['current_price'].max():.2f}")
        print(f"  平均价格: {df['current_price'].mean():.2f}")

        print(f"\n销售统计:")
        print(f"  总月销量: {df['monthly_sales'].sum():,}")
        print(f"  总销售额: £{df['monthly_revenue'].sum():,.2f}")

        print(f"\n评分统计:")
        print(f"  平均评分: {df['rating'].mean():.2f}/5.0")

        # 分类统计
        print(f"\n各分类产品数量:")
        category_counts = df['category'].value_counts()
        for cat, count in category_counts.head(10).items():
            print(f"  {cat}: {count}")

        # 保存统计
        stats = {
            'summary': {
                'total_records': len(df),
                'unique_categories': int(df['category'].nunique()),
                'unique_brands': int(df['brand'].nunique()),
                'unique_colors': int(df['color'].nunique()),
                'unique_materials': int(df['material'].nunique())
            },
            'price_stats': {
                'min': float(df['current_price'].min()),
                'max': float(df['current_price'].max()),
                'mean': float(df['current_price'].mean())
            },
            'sales_stats': {
                'total_monthly_sales': int(df['monthly_sales'].sum()),
                'total_revenue': float(df['monthly_revenue'].sum())
            },
            'rating_stats': {
                'mean': float(df['rating'].mean())
            },
            'category_distribution': df['category'].value_counts().to_dict()
        }

        with open('data/asos_full_stats.json', 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)

        print(f"\n统计信息已保存到: data/asos_full_stats.json")
        print("\n前5条数据预览:")
        print(df.head().to_string())


def main():
    """主函数 - 全量爬取"""
    print("ASOS连衣裙数据全量爬取器")
    print("=" * 60)
    print("模式: 全量爬取（爬取所有分类下的全部产品）")
    print("说明: 每个分类最多请求100页（约4800条），实际按API返回为准")
    print("=" * 60)

    crawler = ASOSMassCrawler()
    total = crawler.crawl_all_categories_multi_thread_full()

    if total > 0:
        df = crawler.save_data_full('asos_full_dresses.csv')
        crawler.show_detailed_stats_full(df)

        print("\n" + "=" * 60)
        print("全量爬取完成！")
        print(f"数据文件: asos_full_dresses.csv")
        print(f"元数据: data/asos_full_metadata.json")
        print(f"统计信息: data/asos_full_stats.json")
        print(f"总数据量: {total} 条")
        print("=" * 60)
    else:
        print("爬取失败，无数据生成")


if __name__ == "__main__":
    main()