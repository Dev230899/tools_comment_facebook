import asyncio
from bs4 import BeautifulSoup
import pyperclip
from core.fb_model import FbCommentHistory, CommentedPost
from core.fb_mongo_handler import FacebookCommentMongoHandler
from config.config import settings
from playwright.async_api import async_playwright
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone
import re

class FbComment:
    def __init__(self):
        self.db_handler = FacebookCommentMongoHandler(settings=settings)

    def gen_content(self, content_post):
        return ""
    
    #region Lấy thời gian
    def parse_relative_time(self, text: str):
        now = datetime.now()
        text_lower = text.lower()

        # Trường hợp đặc biệt: "hôm qua"
        if "hôm qua" in text_lower:
            match_yesterday = re.search(r"hôm qua\s*(\d{1,2}):(\d{2})", text_lower)
            if match_yesterday:
                hour = int(match_yesterday.group(1))
                minute = int(match_yesterday.group(2))
                comment_date = (now - timedelta(days=1)).replace(
                    hour=hour, minute=minute, second=0, microsecond=0
                )
                return comment_date.strftime("%Y-%m-%d %H:%M")

        # Trường hợp: 3 Tháng 7 lúc 14:15
        match_absolute = re.search(
            r"(\d{1,2})\s*tháng\s*(\d{1,2})\s*lúc\s*(\d{1,2}):(\d{2})", text_lower
        )
        if match_absolute:
            day = int(match_absolute.group(1))
            month = int(match_absolute.group(2))
            hour = int(match_absolute.group(3))
            minute = int(match_absolute.group(4))
            year = now.year
            try:
                comment_datetime = datetime(year, month, day, hour, minute)
                if comment_datetime > now:
                    comment_datetime = datetime(year - 1, month, day, hour, minute)
                return comment_datetime.strftime("%Y-%m-%d %H:%M")
            except ValueError:
                return None

        # Trường hợp: 7/15 hoặc 7/15 lúc 14:20
        match_slash = re.search(
            r"(\d{1,2})-(\d{1,2})(?:\s*lúc\s*(\d{1,2}):(\d{2}))?", text_lower
        )
        if match_slash:
            month = int(match_slash.group(1))
            day = int(match_slash.group(2))
            hour = int(match_slash.group(3)) if match_slash.group(3) else 0
            minute = int(match_slash.group(4)) if match_slash.group(4) else 0
            year = now.year
            try:
                comment_datetime = datetime(year, month, day, hour, minute)
                if comment_datetime > now:
                    comment_datetime = datetime(year - 1, month, day, hour, minute)
                return comment_datetime.strftime("%Y-%m-%d %H:%M")
            except ValueError:
                return None

        # Trường hợp: "2 ngày/phút/giờ/giây trước"
        match_vn_relative = re.search(
            r"(\d+)\s+(giây|phút|giờ|ngày)\s+trước", text_lower
        )
        if match_vn_relative:
            number = int(match_vn_relative.group(1))
            unit = match_vn_relative.group(2)

            if unit == "giây":
                delta = timedelta(seconds=number)
            elif unit == "phút":
                delta = timedelta(minutes=number)
            elif unit == "giờ":
                delta = timedelta(hours=number)
            elif unit == "ngày":
                delta = timedelta(days=number)
            else:
                return None

            comment_date = now - delta
            return comment_date.strftime("%Y-%m-%d %H:%M:%S")

        # Trường hợp thời gian tương đối: 6d / 6w / 6m / 6y
        match_relative = re.search(r"(\d+)\s*(d|w|m|y)", text_lower)
        if match_relative:
            number = int(match_relative.group(1))
            unit = match_relative.group(2)
            if unit == "d":
                delta = timedelta(days=number)
            elif unit == "w":
                delta = timedelta(weeks=number)
            elif unit == "m":
                delta = timedelta(days=30 * number)
            elif unit == "y":
                delta = timedelta(days=365 * number)
            else:
                return None
            comment_date = now - delta
            return comment_date.strftime("%Y-%m-%d")

        return None

    #region Đóng tab
    async def close_tab(self, page):
        try:
            # Tìm nút close bên trong dialog wrapper
            close_tag = page.locator("div.html-div.xdj266r.xat24cr.xexx8yu.xyri2b.x18d9i69.x1c1uobl.xyqm7xq.x1ys307a")
            close_btn = close_tag.locator(
                'div[aria-label="Đóng"], div[aria-label="Close"]'
            )

            # Kiểm tra nút close có tồn tại
            if await close_btn.count() > 0:
                await close_btn.first.click()
        except:
            pass
    #region Tìm bài đăng
    async def find_post(self, page):
        # Lấy tất cả button comment
        while True:
            buttons_locator = page.locator('div[aria-label="Viết bình luận"]')
            buttons = await(buttons_locator.all())

            for btn in buttons:
                cmts = []
                # Scroll tới element nếu cần
                await btn.scroll_into_view_if_needed()
                await btn.wait_for(state="visible")
                # Click comment button
                await btn.click()
                await page.wait_for_timeout(5000)

                dialog_wrapper = page.locator('div.x1fmog5m.xu25z0z.x140muxe.xo1y3bh.x78zum5.xdt5ytf.x1iyjqo2.x1al4vs7')
                if dialog_wrapper:
                    # lấy url bài viết
                    share_btn = dialog_wrapper.get_by_text("Chia sẻ", exact=True)

                    if await share_btn.count() > 0:
                        # Đợi element xuất hiện (attached) — an toàn nhất
                        await share_btn.first.wait_for(state="visible", timeout=5000)
                        # Click
                        await share_btn.first.click()
                        
                        
                        copied_btn = page.get_by_text("Sao chép liên kết", exact=True)
                        await copied_btn.first.wait_for(state="visible")
                        if await copied_btn.count() > 0:
                            await copied_btn.first.click(force=True)                 
                        copied_link = pyperclip.paste()
                        # Clear clipboard
                        pyperclip.copy("")

                    html_content = await dialog_wrapper.evaluate("el => el.innerHTML")
                    soup = BeautifulSoup(html_content, "html.parser")

                    # nội dung bài đăng
                    try:
                        content = soup.find("div",{"data-ad-rendering-role":"story_message"}).text.strip()
                    except:
                        content = ""
                    # ngày đăng
                    post_date = self.parse_relative_time(
                        soup.find(
                            "span",
                            {
                                "class": "x1rg5ohu x6ikm8r x10wlt62 x16dsc37 xt0b8zv"
                            }).text.strip()
                    )

                    # bình luận bài đăng
                    comment_text = self.gen_content("")
                    input_comment = page.locator('div[aria-placeholder="Viết bình luận..."]')
                    await input_comment.first.click()
                    await page.keyboard.insert_text(".")
                    await asyncio.sleep(5)
                    await page.keyboard.press("Enter")
                    # cmt = {
                    #     "text": comment_text,
                    #     "comment_time": datetime.now(timezone.utc).date().isoformat()                                
                    # }                      
                    cmt  = CommentedPost(commented_at = datetime.now(timezone.utc).date().isoformat(), comment_text = comment_text)
                    cmts.append(cmt)
                    comment_log = FbCommentHistory(
                        post_url = copied_link,
                        commented = cmts
                    )

                await page.wait_for_timeout(5000)
                reached_bottom = await page.evaluate(
                        """
                    () => {
                        return (window.innerHeight + window.scrollY) >= document.body.scrollHeight;
                    }
                    """
                    )
                if reached_bottom:
                    print("Đã cuộn tới cuối trang.")
                    break

    async def process_newsfeed(self):  
        print()

    #region Main
    async def main(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context(
                permissions=["clipboard-read", "clipboard-write"]
            )
            page = await context.new_page()
            cookies_path = Path("./data/facebook_cookies.json")
            cookies = json.loads(cookies_path.read_text(encoding="utf-8"))
            await context.add_cookies(cookies)

            await page.goto("https://www.facebook.com/")
            await page.wait_for_timeout(5000)
            
            await self.find_post(page)