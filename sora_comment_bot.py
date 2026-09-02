import asyncio
import sys
import logging
import json
import os
import random
from datetime import datetime
from typing import List, Dict, Any, Optional

# 导入bilibili-api库相关模块
from bilibili_api import search, video, comment
from bilibili_api.comment import CommentResourceType
from bilibili_api.search import SearchObjectType
from bilibili_api.utils.network import Credential
from bilibili_api.search import OrderVideo


# 获取脚本所在目录，确保配置文件路径正确
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def get_script_path(filename: str) -> str:
    """获取相对于脚本目录的文件路径"""
    return os.path.join(SCRIPT_DIR, filename)


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(get_script_path('luoxi_bot.log'), encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class LuoxiCommentBot:
    """春日野穹评论机器人"""
    
    def __init__(self, sessdata: str = None, bili_jct: str = None, ac_time_value: str = None, config_file: str = None):
        """
        初始化机器人
        
        Args:
            sessdata (str): B站的SESSDATA Cookie值
            bili_jct (str): B站的bili_jct Cookie值
            ac_time_value (str): B站的ac_time_value Cookie值（用于刷新Cookie）
            config_file (str): 配置文件路径
        """
        # 加载配置
        self.config = self._load_config(config_file)
        
        # 创建凭据对象
        self.credential = Credential()
        if sessdata and bili_jct:
            self.credential.sessdata = sessdata
            self.credential.bili_jct = bili_jct
            if ac_time_value:
                self.credential.ac_time_value = ac_time_value
                logger.info("已使用提供的凭据初始化（包含ac_time_value）")
            else:
                logger.info("已使用提供的凭据初始化")
        else:
            logger.warning("未提供完整的登录凭据，部分功能可能受限")
        
        # 搜索关键词
        self.keyword = self.config.get("keyword", "春日野穹")
        # 备用搜索关键词
        self.backup_keywords = self.config.get("backup_keywords", ["穹妹", "kasuganosora"])
        # 评论内容模板
        self.comment_templates = self.config.get("comment_templates", [
            "In solitude, where we are least alone"
        ])
        # 最大搜索页数
        self.max_pages = self.config.get("max_pages", 10)
        # 每页视频数量
        self.page_size = self.config.get("page_size", 20)
        # 请求间隔（秒）
        self.min_request_interval = self.config.get("min_request_interval", 3)
        self.max_request_interval = self.config.get("max_request_interval", 8)
        self.request_interval = (self.min_request_interval + self.max_request_interval) / 2
        
        # 评论间隔（秒）
        self.comment_interval = self.config.get("comment_interval", 60)
        # 并发请求数
        self.max_concurrent_requests = self.config.get("max_concurrent_requests", 3)
        # 监控间隔（秒）
        self.monitor_interval = self.config.get("monitor_interval", 600)
        # 是否启用分时间范围搜索
        self.enable_time_range_search = self.config.get("enable_time_range_search", True)
        # 搜索的时间范围（月数）
        self.time_range_months = self.config.get("time_range_months", 6)
        # 已评论过的视频ID集合，避免重复评论
        self.commented_videos = self._load_commented_videos()
        # 评论计数器，用于轮换评论内容
        self.comment_counter = 0
        # 请求信号量，控制并发数
        self.semaphore = asyncio.Semaphore(self.max_concurrent_requests)
    
    def _load_config(self, config_file: str = None) -> Dict[str, Any]:
        """
        加载配置文件
        
        Args:
            config_file (str): 配置文件路径
            
        Returns:
            Dict[str, Any]: 配置字典
        """
        default_config = {
            "keyword": "春日野穹",
            "backup_keywords": ["穹妹", "kasuganosora"],
            "comment_templates": [
                "In solitude, where we are least alone"
            ],
            "max_pages": 10,
            "page_size": 20,
            "min_request_interval": 3,
            "max_request_interval": 8,
            "comment_interval": 60,
            "monitor_interval": 600,
            "search_order": "pubdate",
            "enable_time_range_search": True,
            "time_range_months": 6,
            "commented_videos_file": "commented_videos.json",
            "log_level": "INFO",
            "log_file": "luoxi_bot.log",
            "max_concurrent_requests": 3
        }
        
        # 如果没有指定配置文件，使用脚本目录下的默认配置文件
        if not config_file:
            config_file = get_script_path("config.json")
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
                    logger.info(f"已加载配置文件: {config_file}")
            except Exception as e:
                logger.error(f"加载配置文件失败: {e}")
        
        return default_config
    
    def _load_commented_videos(self) -> set:
        """
        加载已评论过的视频ID
        
        Returns:
            set: 已评论过的视频ID集合
        """
        commented_videos_file = self.config.get("commented_videos_file", "commented_videos.json")
        # 使用绝对路径
        commented_videos_path = get_script_path(commented_videos_file)
        if os.path.exists(commented_videos_path):
            try:
                with open(commented_videos_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    logger.info(f"已加载 {len(data)} 个已评论视频ID")
                    return set(data)
            except Exception as e:
                logger.error(f"加载已评论视频ID失败: {e}")
        
        return set()
    
    def _save_commented_videos(self):
        """保存已评论过的视频ID"""
        commented_videos_file = self.config.get("commented_videos_file", "commented_videos.json")
        # 使用绝对路径
        commented_videos_path = get_script_path(commented_videos_file)
        try:
            with open(commented_videos_path, 'w', encoding='utf-8') as f:
                json.dump(list(self.commented_videos), f, ensure_ascii=False, indent=2)
            logger.info(f"已保存 {len(self.commented_videos)} 个已评论视频ID")
        except Exception as e:
            logger.error(f"保存已评论视频ID失败: {e}")
    
    async def _process_video_with_semaphore(self, video_info: Dict[str, Any]) -> bool:
        """
        使用信号量处理视频
        
        Args:
            video_info (Dict[str, Any]): 视频信息
            
        Returns:
            bool: 是否成功处理视频
        """
        async with self.semaphore:
            bvid = video_info.get("bvid")
            title = video_info.get("title", "未知标题")
            
            logger.info(f"处理视频: {title} (BV号: {bvid})")
            
            # 检查是否已经评论过
            if bvid in self.commented_videos:
                logger.info(f"视频 {bvid} 已经评论过，跳过")
                return False
            
            # 检查视频标签是否包含关键词
            if await self.check_video_tags(video_info):
                # 发送评论
                success = await self.send_comment(video_info)
                if success:
                    self._save_commented_videos()
                    # 评论间隔，避免被B站限制
                    logger.info(f"评论发送成功，等待 {self.comment_interval} 秒后处理下一个视频")
                    await asyncio.sleep(self.comment_interval)
                else:
                    # 即使评论失败，也要添加短暂延迟
                    await asyncio.sleep(self.request_interval)
                
                return success
            else:
                logger.info(f"视频 {bvid} 的标签不包含关键词，跳过")
                return False
    
    async def search_videos_with_keyword(self) -> List[Dict[str, Any]]:
        """
        搜索包含关键词的视频，限制最大页数
        
        Returns:
            List[Dict[str, Any]]: 包含关键词的视频列表
        """
        videos = []
        keywords_to_try = [self.keyword] + self.backup_keywords
        
        for keyword in keywords_to_try:
            logger.info(f"正在搜索包含关键词'{keyword}'的视频...")
            try:
                # 如果启用了分时间范围搜索，直接按时间范围搜索
                if self.enable_time_range_search:
                    logger.info("启用时间范围搜索模式，搜索最近 {} 个月的视频...".format(self.time_range_months))
                    videos = await self._search_videos_by_time_range(keyword)
                else:
                    # 正常搜索（无时间范围限制）
                    videos = await self._search_videos_normal(keyword)
                
                if videos:
                    logger.info(f"使用关键词'{keyword}'共找到 {len(videos)} 个视频")
                    break
                else:
                    logger.warning(f"使用关键词'{keyword}'没有找到视频")
            except Exception as e:
                logger.error(f"搜索关键词'{keyword}'时出错: {e}")
                logger.debug("详细错误信息:", exc_info=True)
        
        return videos
    
    async def _search_videos_normal(self, keyword: str, time_start: str = None, time_end: str = None) -> List[Dict[str, Any]]:
        """
        正常搜索视频
        
        Args:
            keyword (str): 搜索关键词
            time_start (str): 开始时间，格式：YYYY-MM-DD
            time_end (str): 结束时间，格式：YYYY-MM-DD
            
        Returns:
            List[Dict[str, Any]]: 视频列表
        """
        videos = []
        page = 1
        batch_count = 0  # 批次计数器
        max_batch_size = 20  # 每批次最多搜索20页，避免触发API限制
        
        # 如果指定了时间范围，减少最大页数限制
        max_pages = self.max_pages if time_start is None else min(20, self.max_pages)
        
        while page <= max_pages:
            logger.info(f"正在搜索第 {page} 页...")
            
            # 构建搜索参数
            search_params = {
                "keyword": keyword,
                "search_type": SearchObjectType.VIDEO,
                "order_type": OrderVideo.PUBDATE,  # 按发布时间排序，最新的在前
                "page": page,
                "page_size": self.page_size
            }
            
            # 如果指定了时间范围，添加到搜索参数
            if time_start and time_end:
                search_params["time_start"] = time_start
                search_params["time_end"] = time_end
            
            result = await search.search_by_type(**search_params)
            
            # 解析搜索结果
            page_videos = self._parse_search_result(result, page)
            if page_videos:
                videos.extend(page_videos)
                logger.info(f"第 {page} 页找到 {len(page_videos)} 个视频，总计 {len(videos)} 个视频")
                page += 1
                batch_count += 1
                
                # 每搜索20页后添加更长的延迟，避免触发API限制
                if batch_count >= max_batch_size:
                    logger.info(f"已搜索 {max_batch_size} 页，暂停 1.5 秒避免触发API限制...")
                    await asyncio.sleep(1.5)
                    batch_count = 0
                else:
                    # 添加延迟避免请求过于频繁
                    await asyncio.sleep(1)
            else:
                logger.info(f"第 {page} 页没有找到视频，搜索结束")
                break
        
        return videos
    
    async def _search_videos_by_time_range(self, keyword: str) -> List[Dict[str, Any]]:
        """
        按时间范围搜索视频，绕过1000个视频的限制
        
        Args:
            keyword (str): 搜索关键词
            
        Returns:
            List[Dict[str, Any]]: 视频列表
        """
        videos = []
        current_date = datetime.now()
        
        # 定义时间范围（最近几个月）- 从当前日期往前推指定月数
        time_ranges = []
        
        # 添加时间范围（共 time_range_months 个月）
        for i in range(self.time_range_months):  # 根据配置添加时间范围
            # 计算目标年月
            total_months = current_date.year * 12 + (current_date.month - 1) - i
            year = total_months // 12
            month = (total_months % 12) + 1
            
            # 计算这个月的开始和结束日期
            start_date = datetime(year, month, 1)
            
            # 计算这个月的最后一天
            if month == 2:
                # 处理闰年2月
                if year % 400 == 0 or (year % 100 != 0 and year % 4 == 0):
                    last_day = 29
                else:
                    last_day = 28
            elif month in [4, 6, 9, 11]:
                last_day = 30
            else:
                last_day = 31
            
            end_date = datetime(year, month, last_day)
            time_ranges.append((start_date, end_date))
        
        # 按时间范围搜索
        for i, (start_date, end_date) in enumerate(time_ranges):
            logger.info(f"搜索时间范围: {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')}")
            
            try:
                # 使用时间范围搜索
                page = 1
                batch_count = 0
                max_pages_per_range = min(20, self.max_pages)  # 每个时间范围最多搜索20页
                
                while page <= max_pages_per_range:
                    logger.info(f"正在搜索时间范围 {i+1}/{len(time_ranges)} 的第 {page} 页...")
                    result = await search.search_by_type(
                        keyword=keyword,
                        search_type=SearchObjectType.VIDEO,
                        order_type=OrderVideo.PUBDATE,  # 按发布时间排序，最新的在前
                        time_start=start_date.strftime('%Y-%m-%d'),
                        time_end=end_date.strftime('%Y-%m-%d'),
                        page=page,
                        page_size=self.page_size
                    )
                    
                    # 解析搜索结果
                    page_videos = self._parse_search_result(result, page)
                    if page_videos:
                        videos.extend(page_videos)
                        logger.info(f"时间范围 {i+1} 第 {page} 页找到 {len(page_videos)} 个视频，总计 {len(videos)} 个视频")
                        page += 1
                        batch_count += 1
                        
                        # 每搜索10页后添加延迟
                        if batch_count >= 10:
                            logger.info(f"已搜索时间范围 {i+1} 的10页，暂停 1.5 秒...")
                            await asyncio.sleep(1.5)
                            batch_count = 0
                        else:
                            await asyncio.sleep(1)
                    else:
                        logger.info(f"时间范围 {i+1} 第 {page} 页没有找到视频，搜索结束")
                        break
                
                # 每个时间范围之间添加延迟
                if i < len(time_ranges) - 1:
                    logger.info(f"时间范围 {i+1} 搜索完成，暂停 1.5 秒...")
                    await asyncio.sleep(1.5)
            
            except Exception as e:
                logger.error(f"搜索时间范围 {i+1} 时出错: {e}")
                logger.debug("详细错误信息:", exc_info=True)
                continue
        
        return videos
    
    def _parse_search_result(self, result: Any, page: int) -> List[Dict[str, Any]]:
        """
        解析搜索结果
        
        Args:
            result (Any): 搜索结果
            page (int): 页码
            
        Returns:
            List[Dict[str, Any]]: 解析后的视频列表
        """
        if not isinstance(result, dict):
            logger.warning(f"第 {page} 页搜索结果不是字典格式: {type(result)}")
            return []
        
        if "result" not in result:
            logger.warning(f"第 {page} 页搜索结果中没有'result'字段")
            return []
        
        result_data = result["result"]
        
        # 如果result是列表，直接使用
        if isinstance(result_data, list):
            return result_data
        
        # 如果result是字典且包含data字段
        if isinstance(result_data, dict) and "data" in result_data:
            data = result_data["data"]
            if isinstance(data, list):
                return data
            else:
                logger.warning(f"第 {page} 页搜索结果中的data不是列表格式: {type(data)}")
                return []
        
        logger.warning(f"第 {page} 页搜索结果结构不符合预期")
        logger.debug(f"result_data前100字符: {str(result_data)[:100]}")
        return []
    
    async def check_video_tags(self, video_info: Dict[str, Any]) -> bool:
        """
        检查视频标签是否包含关键词（包括主关键词和备用关键词）
        
        Args:
            video_info (Dict[str, Any]): 视频信息
            
        Returns:
            bool: 标签是否包含任一关键词
        """
        try:
            # 创建视频对象
            bvid = video_info.get("bvid")
            if not bvid:
                logger.warning("视频信息中没有bvid")
                return False
            
            v = video.Video(bvid=bvid, credential=self.credential)
            
            # 获取视频标签
            tags = await v.get_tags()
            
            # 所有需要检查的关键词
            all_keywords = [self.keyword] + self.backup_keywords
            
            # 检查标签中是否包含任一关键词
            for tag in tags:
                tag_name = tag.get("tag_name", "")
                for keyword in all_keywords:
                    if keyword in tag_name:
                        logger.info(f"视频 {bvid} 的标签 '{tag_name}' 包含关键词 '{keyword}'")
                        return True
            
            logger.info(f"视频 {bvid} 的标签不包含任何关键词: {all_keywords}")
            return False
        except Exception as e:
            logger.error(f"检查视频标签时出错: {e}")
            logger.debug("详细错误信息:", exc_info=True)
            return False
    
    async def send_comment(self, video_info: Dict[str, Any]) -> bool:
        """
        发送评论
        
        Args:
            video_info (Dict[str, Any]): 视频信息
            
        Returns:
            bool: 评论是否发送成功
        """
        try:
            # 获取视频ID
            bvid = video_info.get("bvid")
            aid = video_info.get("aid")
            
            if not bvid and not aid:
                logger.warning("视频信息中没有bvid或aid")
                return False
            
            # 创建视频对象获取aid
            if not aid:
                v = video.Video(bvid=bvid, credential=self.credential)
                aid = await v.get_aid()
            
            # 获取不同的评论内容
            comment_text = self.comment_templates[self.comment_counter % len(self.comment_templates)]
            self.comment_counter += 1
            
            logger.info(f"正在向视频 {bvid} (aid: {aid}) 发送评论: {comment_text}")
            
            # 发送评论
            result = await comment.send_comment(
                text=comment_text,
                oid=aid,
                type_=CommentResourceType.VIDEO,
                credential=self.credential
            )
            
            logger.debug(f"评论发送结果: {result}")
            
            if isinstance(result, dict):
                if result.get("code") == 0 or "success_toast" in result:
                    logger.info(f"成功向视频 {bvid} 发送评论")
                    # 添加到已评论集合
                    self.commented_videos.add(bvid)
                    return True
                else:
                    error_msg = result.get('message', '未知错误')
                    error_code = result.get('code', '未知错误码')
                    logger.warning(f"向视频 {bvid} 发送评论失败: 错误码 {error_code}, 错误信息: {error_msg}")
                    
                    # 特殊处理一些已知错误
                    if error_code == 12051:  # 重复评论错误
                        logger.info(f"视频 {bvid} 已有相同评论，添加到已评论集合")
                        self.commented_videos.add(bvid)
                    
                    return False
            else:
                logger.warning(f"向视频 {bvid} 发送评论失败: 返回结果不是字典格式")
                return False
        except Exception as e:
            logger.error(f"发送评论时出错: {e}")
            logger.debug("详细错误信息:", exc_info=True)
            return False
    
    async def run(self):
        """
        运行春日野穹评论机器人，持续监控新视频
        """
        logger.info("=" * 50)
        logger.info("春日野穹评论机器人启动")
        logger.info("=" * 50)
        logger.info(f"搜索关键词: {self.keyword}")
        logger.info(f"备用关键词: {self.backup_keywords}")
        logger.info(f"监控间隔: {self.monitor_interval}秒")
        
        # 持续监控循环
        while True:
            try:
                logger.info("开始新一轮搜索...")
                
                # 搜索视频
                logger.info(f"开始搜索视频，关键词: {self.keyword}")
                videos = await self.search_videos_with_keyword()
                
                if not videos:
                    logger.warning("没有找到相关视频")
                else:
                    logger.info(f"找到 {len(videos)} 个相关视频")
                    
                    # 统计变量
                    success_count = 0
                    skip_count = 0
                    error_count = 0
                    
                    # 处理每个视频
                    for i, video_info in enumerate(videos):
                        try:
                            bvid = video_info.get("bvid", "未知")
                            title = video_info.get("title", "未知标题")
                            logger.info(f"处理第 {i+1}/{len(videos)} 个视频: {title} (BV号: {bvid})")
                            
                            # 检查是否已经评论过
                            if bvid in self.commented_videos:
                                logger.info(f"视频 {bvid} 已经评论过，跳过")
                                skip_count += 1
                                continue
                            
                            # 检查视频标签是否包含关键词
                            if not await self.check_video_tags(video_info):
                                logger.info(f"视频 {bvid} 的标签不包含关键词，跳过")
                                continue
                            
                            # 发送评论
                            if await self.send_comment(video_info):
                                success_count += 1
                            else:
                                error_count += 1
                            
                            # 保存已评论视频ID
                            self._save_commented_videos()
                            
                            # 添加延迟，避免请求过于频繁
                            if i < len(videos) - 1:  # 最后一个视频不需要等待
                                delay = random.uniform(self.min_request_interval, self.max_request_interval)
                                logger.info(f"等待 {delay:.2f} 秒后继续...")
                                await asyncio.sleep(delay)
                        
                        except Exception as e:
                            error_count += 1
                            logger.error(f"处理视频时出错: {e}")
                            logger.debug("详细错误信息:", exc_info=True)
                            continue
                    
                    # 输出统计结果
                    logger.info("=" * 50)
                    logger.info("本轮评论任务完成")
                    logger.info(f"成功评论: {success_count} 个视频")
                    logger.info(f"跳过视频: {skip_count} 个视频")
                    logger.info(f"失败视频: {error_count} 个视频")
                    logger.info("=" * 50)
                
                # 等待下一轮监控
                logger.info(f"等待 {self.monitor_interval} 秒后进行下一轮搜索...")
                await asyncio.sleep(self.monitor_interval)
                
            except Exception as e:
                logger.error(f"运行过程中出错: {e}")
                logger.debug("详细错误信息:", exc_info=True)
                
                # 出错后等待一段时间再继续
                logger.info("等待 60 秒后重试...")
                await asyncio.sleep(60)


async def main():
    """主函数"""
    try:
        print("=== 春日野穹评论机器人 ===")
        print("本程序会在包含'春日野穹'、'穹妹'或'kasuganosora'等关键词的视频标签下自动发送评论")
        
        # 初始化凭据
        sessdata = None
        bili_jct = None
        ac_time_value = None
        
        # 使用脚本目录下的cookies.json
        cookies_path = get_script_path("cookies.json")
        if os.path.exists(cookies_path):
            try:
                with open(cookies_path, "r", encoding="utf-8") as f:
                    cookies_data = json.load(f)
                    sessdata = cookies_data.get("SESSDATA", "")
                    bili_jct = cookies_data.get("bili_jct", "")
                    ac_time_value = cookies_data.get("ac_time_value", "")
                    print("成功从cookies.json加载凭据")
            except Exception as e:
                print(f"加载cookies.json失败: {e}")
        
        if not sessdata or not bili_jct:
            print("警告: 未提供完整的登录凭据，部分功能可能受限")
            print(f"请确保 {cookies_path} 文件存在并包含有效的SESSDATA和bili_jct值")
            sessdata = ""
            bili_jct = ""
        
        # 创建评论机器人
        bot = LuoxiCommentBot(
            sessdata=sessdata,
            bili_jct=bili_jct,
            ac_time_value=ac_time_value
        )
        
        # 运行机器人
        await bot.run()
        
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 设置Windows事件循环策略
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # 运行主函数
    asyncio.run(main())