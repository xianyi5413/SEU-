import os
import time
import requests
import urllib3
from tqdm import tqdm

# 禁用 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class SEUDownloader:
    def __init__(self, jwt_token):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://cvs.seu.edu.cn/jy-application-resourcemanage-ui/',
            'Origin': 'https://cvs.seu.edu.cn',
            'jwt-token': jwt_token,
        })
        self.api_url = "https://cvs.seu.edu.cn/jy-application-resourcemanage/v1/course_vod_urls_new"
        self.output_dir = "F:\\Python files\\SEU_课程视频"
        os.makedirs(self.output_dir, exist_ok=True)

    def get_video_list(self, course_id):
        """获取课程对应的视频片段列表"""
        try:
            res = self.session.get(f"{self.api_url}?courseId={course_id}", verify=False, timeout=10).json()
            if res.get('ok') and res.get('data'):
                return res['data'].get('courseVodViewList', [])
        except Exception as e:
            print(f"❌ 获取课程 {course_id} 数据失败: {e}")
        return []

    def download_video(self, url, filepath):
        """带重试机制的进度条下载"""
        if os.path.exists(filepath):
            print(f"⏭️ 已存在跳过: {os.path.basename(filepath)}")
            return True

        for attempt in range(3):
            try:
                with self.session.get(url, stream=True, verify=False, timeout=30) as r:
                    r.raise_for_status()
                    total_size = int(r.headers.get('content-length', 0))
                    
                    with open(filepath, 'wb') as f, tqdm(
                        total=total_size, unit='iB', unit_scale=True, desc=os.path.basename(filepath)
                    ) as pbar:
                        for chunk in r.iter_content(chunk_size=8192):
                            f.write(chunk)
                            pbar.update(len(chunk))
                    return True
            except Exception as e:
                time.sleep(2)
        
        print(f"❌ 下载失败: {filepath}")
        return False

    def process_courses(self, course_list):
        """批量处理并下载"""
        for date, courses in course_list:
            print(f"\n📅 正在处理日期: {date}")
            for idx, course_id in enumerate(courses, 1):
                videos = self.get_video_list(course_id)
                if not videos:
                    continue
                
                for v in videos:
                    url = v.get('url')
                    if not url:
                        continue
                        
                    vod_id, view_num = v.get('vodId', 1), v.get('viewNum', 1)
                    filename = f"{date}_课程{idx}_片段{view_num}_ID{course_id}_{vod_id}.mp4"
                    self.download_video(url, os.path.join(self.output_dir, filename))
                time.sleep(0.5)

def parse_course_file(filename="课程列表.txt"):
    """解析 TXT 文件，返回 [(日期, [课程ID列表]), ...]"""
    course_list = []
    current_date = None
    
    if not os.path.exists(filename):
        print(f"❌ 未找到文件: {filename}")
        return []

    with open(filename, 'r', encoding='utf-8') as f:
        for line in f.read().splitlines():
            line = line.strip()
            if line.isdigit() and len(line) == 8:
                current_date = line
            elif 'courseId=' in line and current_date:
                course_id = line.split('courseId=')[-1]
                # 按日期分组追加课程 ID
                if not course_list or course_list[-1][0] != current_date:
                    course_list.append((current_date, [course_id]))
                else:
                    course_list[-1][1].append(course_id)
                    
    return course_list

def main():
    jwt_token = input("🔑 请输入 JWT Token: ").strip()
    if not jwt_token:
        return
        
    downloader = SEUDownloader(jwt_token)
    choice = input("1. 从文件读取 (课程列表.txt)\n2. 手动输入单门课程\n请选择 (1/2): ").strip()
    
    if choice == "1":
        file_name = input("📁 请输入文件名 (直接回车默认读取 课程列表.txt): ").strip() or "课程列表.txt"
        course_list = parse_course_file(file_name)
        if course_list and input(f"\n✅ 成功解析 {len(course_list)} 个日期的课程，是否开始下载? (y/n): ").strip().lower() == 'y':
            downloader.process_courses(course_list)
    else:
        course_id = input("📝 请输入课程ID: ").strip()
        date_str = input("📅 请输入日期(YYYYMMDD): ").strip()
        downloader.process_courses([(date_str, [course_id])])

if __name__ == "__main__":
    main()