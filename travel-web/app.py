import os
import requests
import json
from pathlib import Path
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import time
import random
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 允许 50MB 请求体
from concurrent.futures import ThreadPoolExecutor
# 加载 .env 文件中的环境变量
load_dotenv(Path(__file__).resolve().parent / ".env")
import db
db.init_db()

@app.before_request
def handle_preflight():
    if request.method == 'OPTIONS':
        return '', 204

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    return response

# 配置 DeepSeek API Key
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")

def safe_text(value):
    if value is None:
        return ''
    text = str(value)
    return text.encode('ascii', 'replace').decode('ascii')


def debug_log(stage, **kwargs):
    detail = ", ".join(f"{key}={safe_text(value)}" for key, value in kwargs.items())
    print(f"[DEBUG] {safe_text(stage)}" + (f" | {detail}" if detail else ""))

def call_llm(prompt_messages, temperature=0.7, max_tokens=1024):
    """
    调用 DeepSeek LLM API。
    prompt_messages: 消息列表，格式为 [{"role": "system", "content": "..."}]
    """
    # Mock 模式：如果没有设置 API Key，则返回预设数据
    if not DEEPSEEK_API_KEY:
        print("Running in Mock Mode (DEEPSEEK_API_KEY not set).")
        time.sleep(random.uniform(0.8, 1.2)) # 模拟网络延迟

        # 根据请求类型返回不同的 Mock 数据
        # 这里简化处理，可以根据 prompt_messages 的内容进一步细化 Mock 返回
        # 目前只针对 generateTrip 返回一个简单的 Mock 行程
        mock_trip_text = """
Day 1: 抵达北京，入住酒店。
下午：天安门广场、故宫博物院。晚餐：全聚德烤鸭。
Day 2: 上午：八达岭长城。下午：明十三陵。晚餐：簋街小吃。
Day 3: 上午：颐和园。下午：清华大学或北京大学。晚上：三里屯。
"""
        mock_journal_html = """
<div class="journal-content">
  <h1>🏮 北京3日·漫游小记</h1>
  <hr class="divider">
   <p>这是一趟精心规划的北京之旅，融合了古都的文化底蕴与现代都市的活力。</p>
  <div class="itinerary-box">
    <div class="it-title">📋 行程速览</div>
    Day1：天安门，故宫，烤鸭。
    Day2：长城，明十三陵，簋街。
    Day3：颐和园，大学，三里屯。
  </div>
  <div class="tips-box">
    <p>🏯 必游：故宫</p>
    <p>🍜 必吃：烤鸭</p>
    <p>💡 贴士：多穿鞋，多走路</p>
  </div>
  <p class="signature">—— AI 旅行手账 · 2026.07.07</p>
</div>
"""
        mock_chat_reply = {"reply": "故宫是中国最大的古代文化艺术博物馆，建议您至少安排半天时间游览。", "apply": "📌 故宫深度游：建议租用导览器，详细了解每个殿堂的历史。"}

                # 简单的逻辑判断来返回不同的mock数据
        if any("生成行程" in m["content"] for m in prompt_messages if m["role"] == "user"):
            # When combined with daily tips generation, return trip text
            # The second call (tips) will be matched below
                        return mock_trip_text
        elif any("旅游小贴士" in m["content"] or "每日贴士" in m["content"] for m in prompt_messages if m["role"] == "system"):
            # Mock for daily tips
            return json.dumps([
                ["天安门广场建议早上去", "故宫门票需提前预约"],
                ["长城建议坐S2火车", "带足水和零食"],
                ["颐和园下午去光线最好", "北大清华需预约入校"]
            ])
        elif any("生成手账" in m["content"] for m in prompt_messages if m["role"] == "user") and "JSON" in prompt_messages[0]["content"]:
            # Mock for new journal JSON generation
            return json.dumps({
                "title": "🏮 北京3日·漫游小记",
                "timeline": [
                    {"photoIndex": 0, "label": "Day1 上午", "event": "故宫", "desc": "红墙黄瓦，气势恢宏"},
                    {"photoIndex": 1, "label": "Day2 下午", "event": "长城", "desc": "蜿蜒盘旋，雄伟壮观"}
                ],
                "moodText": "古都魅力无限，每一步都是历史的足迹！",
                "photoCaptions": ["故宫一角", "长城雄姿"]
            })
        elif any("生成手账" in m["content"] for m in prompt_messages if m["role"] == "user"):
            return mock_journal_html # Fallback to old mock if not specifically asking for JSON
        elif any("烤鸭" in m["content"] for m in prompt_messages if m["role"] == "user"):
            return json.dumps(mock_chat_reply)
        else:
            return json.dumps({"reply": "Mock回复：您的问题很有趣，请提供更多信息。", "apply": ""})



    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
    }
    payload = {
        "model": "deepseek-chat", # 或者其他兼容模型
        "messages": prompt_messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    try:
        response = requests.post("https://api.deepseek.com/v1/chat/completions", headers=headers, json=payload, timeout=30)
        response.raise_for_status() # Raises HTTPError for bad responses (4xx or 5xx)
        return response.json()["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        print(f"Error calling LLM API: {e}")
        return json.dumps({"error": f"Failed to communicate with LLM API: {e}"})

def generate_background_image(destination, style="magazine"):
    api_key = os.environ.get("SILICONFLOW_API_KEY")
    if not api_key:
        debug_log("generate_background_image.skipped", reason="missing_api_key")
        return None

    style_aliases = {
        "杂志风": "magazine",
        "小清新": "fresh",
        "复古风": "vintage",
        "magazine": "magazine",
        "fresh": "fresh",
        "vintage": "vintage",
    }
    style_key = style_aliases.get(style, "magazine")

    style_prompts = {
        "magazine": f"水彩手绘风格，{destination}城市地标剪影，暖色调米色背景，中央大面积柔和留白，四周复古邮票装饰。手账背景纸。无文字无水印。",
        "fresh": f"清新水彩插画，{destination}自然风光，淡绿淡蓝，中央大面积留白，四周植物花卉装饰。手账背景纸。无文字无水印。",
        "vintage": f"做旧牛皮纸纹理，{destination}古典建筑线稿，棕褐色调，中央大面积留白。旅行日志背景纸。无文字无水印。"
    }
    prompt_text = style_prompts.get(style_key, style_prompts["magazine"])
    payload = {
        "model": "Qwen/Qwen-Image",
        "prompt": prompt_text,
        "negative_prompt": "文字,字母,水印,人物,杂乱,暗沉,模糊,低质量,画面过满",
        "image_size": "1140x1472",
        "cfg": 4.0
    }
    debug_log("generate_background_image.request", destination=destination, style=style, model=payload["model"])

    try:
        response = requests.post(
            "https://api.siliconflow.cn/v1/images/generations",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        debug_log("generate_background_image.response", status_code=response.status_code, has_images="images" in data)
    except requests.exceptions.RequestException as e:
        debug_log("generate_background_image.error", error=e)
        return None
    except ValueError as e:
        debug_log("generate_background_image.parse_error", error=e)
        return None

    try:
        image_url = data["images"][0]["url"]
        debug_log("generate_background_image.success", image_url=image_url)
        return image_url
    except (KeyError, IndexError, TypeError):
        debug_log("generate_background_image.unexpected_response", response=data)
        return None

def generate_journal_data(destination, days, trip_text, photo_count):
    if not destination or not days or not trip_text:
        return {"error": "目的地、天数和行程内容是生成手账的必填项"}

    safe_photo_count = max(1, int(photo_count))
    system_prompt = (
        "你是一位旅行手账编辑。请根据用户提供的行程内容生成手账信息，并严格返回纯JSON。"
        "不要输出Markdown代码块，不要输出表格，不要输出*号列表，不要输出JSON以外的任何说明。"
        "JSON结构必须是："
        "{\"title\":\"手账标题（8-15字，含emoji前缀）\","
        "\"timeline\":[{\"photoIndex\":0,\"label\":\"Day1 08:00\",\"event\":\"故宫\",\"desc\":\"一句话描述\"}],"
        "\"moodText\":\"随机生成一句旅行心情文案（20-30字）\","
        "\"photoCaptions\":[\"照片1的描述\",\"照片2的描述\"]}。"
        f"timeline必须输出{safe_photo_count}个节点，photoIndex必须从0开始连续递增到{safe_photo_count - 1}。"
        "时间节点要根据总天数均匀分布在行程中，label格式保持类似Day1 08:00。"
        f"photoCaptions必须输出{safe_photo_count}条，并与photoIndex顺序对应。"
    )
    user_prompt = (
        f"目的地：{destination}\n"
        f"天数：{days}\n"
        f"行程内容：{trip_text}\n"
        "请仅返回纯JSON，不要Markdown代码块。"
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    journal_json_str = call_llm(messages, max_tokens=1000)

    try:
        journal_data = json.loads(journal_json_str) 
    except json.JSONDecodeError as e:
        print(f"Error parsing DeepSeek journal JSON: {e}, Raw response: {journal_json_str}")
        return {"error": "DeepSeek返回的JSON格式不正确"}

    required_keys = {"title", "timeline", "moodText", "photoCaptions"}
    if not isinstance(journal_data, dict) or not required_keys.issubset(journal_data.keys()):
        return {"error": "DeepSeek返回的手账数据字段不完整"}
    return journal_data

def generate_daily_tips(destination, days, trip_text):
    """
    根据完整的行程文本，为每一天分别生成 2-3 条亮点/贴士。
    返回一个列表，元素数量等于天数，每个元素是字符串列表。
    """
    system_prompt = (
        "你是一位熟悉当地文化的旅行达人。"
        "请根据用户提供的完整行程，为每一天分别生成旅游小贴士。"
        "要求：\n"
        "1. 分析该天行程中涉及的景点/地点，给出具体的建议，不要笼统。\n"
        "2. 可以是：当地风俗注意事项、拍照最佳时间、必吃美食推荐、省钱技巧、交通提醒等。\n"
        "3. 每天输出恰好 2 条，每条 15-25 字。\n"
        "4. 严格返回纯 JSON 数组，不要 Markdown 代码块，不要任何额外文字。\n"
        "格式示例：\n"
        '[\n'
        '  ["天安门广场建议早上去，避开旅游团高峰", "故宫门票需提前在官网预约，周一闭馆"],\n'
        '  ["八达岭长城建议坐 S2 线火车，沿途风景美", "带足水和零食，山上价格较贵"]\n'
        ']\n'
        "数组元素数量必须等于行程总天数。每元素内恰好 2 条字符串。"
    )
    user_prompt = (
        f"目的地：{destination}\n"
        f"天数：{days}\n"
        f"完整行程内容：\n{trip_text}\n"
        "请严格按 JSON 数组格式输出每日贴士。"
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    tips_json_str = call_llm(messages, temperature=0.6, max_tokens=600)
    try:
        tips = json.loads(tips_json_str)
        if isinstance(tips, list) and len(tips) > 0:
            # 确保返回与天数匹配
            safe_days = max(1, int(days))
            while len(tips) < safe_days:
                tips.append(["享受旅途中的每个瞬间", "注意安全，祝旅途愉快"])
            # 确保每个元素是列表且有 2 条
            tips = [ (item if isinstance(item, list) else [str(item)]) for item in tips ]
            tips = [ (item + ["放慢脚步，感受当地风情"])[:2] if len(item) < 2 else item[:2] for item in tips ]
            return tips
    except (json.JSONDecodeError, TypeError, ValueError):
        print(f"[generate_daily_tips] JSON parse failed, raw: {tips_json_str}")

    # fallback: 根据天数生成默认贴士
    return [["享受旅途中的每个瞬间", "注意安全，祝旅途愉快"] for _ in range(max(1, int(days)))]

def build_trip_prompt(data):
    """把用户输入拼成高质量 Prompt"""
    def safe_int(value, default=1):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default
    
    # 根据同行人调整语气 
    companion_map = { 
        "独自": "独自旅行，注重个人体验和安全", 
        "情侣": "情侣出游，注重浪漫氛围和拍照打卡", 
        "朋友": "朋友结伴，注重互动体验和性价比", 
        "父母": "带父母出行，行程需轻松不赶路，注重舒适度", 
        "带娃": "亲子游，需要适合儿童的景点和充足休息时间" 
    } 
    
        # 根据预算定档位（6档精确金额约束，不再用笼统的"穷游/舒适/享受"）
    budget = safe_int(data.get('budget', 3000), 3000)
    days_value = max(1, min(safe_int(data.get('days', 1), 1), 10))
    daily_budget = budget // days_value

    if budget < 100:
        budget_hint = "严重不足(总{}元,每人每天约{}元),只能逛免费公园".format(budget, daily_budget)
    elif budget < 300:
        budget_hint = "极低(总{}元,每人每天约{}元),仅够便利店简餐+公交,青旅床位".format(budget, daily_budget)
    elif budget < 800:
        budget_hint = "偏低(总{}元,每人每天约{}元),免费/低价景点,简餐,经济住宿".format(budget, daily_budget)
    elif budget < 2000:
        budget_hint = "适中偏紧(总{}元,每人每天约{}元),可去1-2个收费景点,普通餐厅".format(budget, daily_budget)
    elif budget < 4000:
        budget_hint = "舒适(总{}元,每人每天约{}元),主要景点+打车+特色餐厅".format(budget, daily_budget)
    else:
        budget_hint = "充裕(总{}元,每人每天约{}元),所有景点+专车+高档餐厅".format(budget, daily_budget) 
    
    # 根据出行月份给季节提示 
    month = safe_int(data.get('month', 10), 10) 
    if month in [3,4,5]: 
        season_hint = "春季出行，注意早晚温差，适合赏花踏青" 
    elif month in [6,7,8]: 
        season_hint = "夏季出行，注意防暑防晒，室内景点优先安排午后" 
    elif month in [9,10,11]: 
        season_hint = "秋季出行，天气最佳，适合户外景点和拍照" 
    else: 
        season_hint = "冬季出行，注意保暖，室内景点和温泉优先" 
    
    # 拼接最终 Prompt 
    prompt = f"""你是资深旅行规划师。请严格根据以下信息生成行程。
请注意，行程内容必须是纯文字段落，严禁使用表格、Markdown的*号列表或任何其他特殊格式。
请直接输出行程内容，不要有任何开场白、确认语或额外说明。

【基本信息】
目的地：{data['destination']}
天数：{days_value}天
预算：{data['budget']}元/人（每日约{daily_budget}元，{budget_hint}）
出行月份：{data['month']}月（{season_hint}）
同行人：{companion_map.get(data['companion'], '')}
偏好标签：{data.get('preference','')}
特殊要求：{data.get('notes','无')}

【输出要求】
请严格使用多行格式，每一天单独一段，格式示例：
Day 1: 抵达后安排
上午：...
下午：...
晚上：...
Day 2: ...
请控制总共输出在 600 字左右，内容完整且易读。
行程应结构清晰，以“Day X: [主题]”开头，然后分“上午”“下午”“晚上”三个时段描述。
每个景点可简要注明“停留时间”和“交通方式”。
每餐推荐可简要提及类型与预算范围，无需写出完整价格表。
请直接输出行程内容，不要确认语。"""
    
    return prompt

@app.route('/')
def index():
    return jsonify({"message": "旅行手账 API 服务已启动", "version": "1.0"})

#注册用户
@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.json
        if data is None:
            return jsonify({"success": False, "error": "请求格式错误"}), 400
        name = data.get('name')
        password = data.get('password')
        if not name or not password:
            return jsonify({"success": False, "error": "用户名和密码不能为空"}), 400
        success = db.add_user(name, password)
        if success:
            return jsonify({"success": True, "message": "注册成功"})
        else:
            return jsonify({"success": False, "error": "用户名已存在"}), 409
    except Exception as e:
        print(f"[register error] {e}")
        return jsonify({"error": str(e)}), 500

    
#用户登录
@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.json
        if data is None:
            return jsonify({"success": False, "error": "请求格式错误"}), 400
        name = data.get('name')
        password = data.get('password')
        if not name or not password:
            return jsonify({"success": False, "error": "用户名和密码不能为空"}), 400
        user_id = db.check_user(name, password)
        if user_id != -1:
            return jsonify({"success": True, "userId": user_id, "message": "登录成功"})
        else:
            return jsonify({"success": False, "error": "用户名或密码错误"}), 401
    except Exception as e:
        print(f"[login error] {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/trip/generate', methods=['POST'])
def generate_trip():
    try:
        data = request.json
        # Extract all parameters from the frontend
        destination = data.get('dest')
        days = data.get('days')
        budget = data.get('budget',0)
        month = data.get('month',1)
        companion = data.get('companion','')
        preferences = data.get('preferences', []) or []
        preference_str = ','.join(preferences)
        notes = data.get('notes','')

        if not destination or not days:
            return jsonify({"error": "目的地和天数是必填项"}), 400

        #初始行程数据存进数据库
        user_id = data.get('user_id')
        if not user_id:
            return jsonify({"error": "未登录，请先登录"}), 401
        trip_id = db.save_basic_trip(
            user_id=user_id,
            destination=destination,
            days=days,
            budget=budget,
            month=month,
            companion=companion,
            preference=preference_str,
            notes=notes
        )
        data['destination'] = destination
        data['preference'] = preference_str
        # Build the prompt using the new function
        user_prompt = build_trip_prompt(data)
        
        messages = [
            {"role": "system", "content": "你是一个专业的旅行规划师,能够根据用户的需求生成简洁且实用的旅行行程。要求禁止使用表格、禁止使用Markdown格式的*号列表。用纯文字段落输出。"},
            {"role": "user", "content": user_prompt}
        ]

        trip_text = call_llm(messages, max_tokens=900)
        if isinstance(trip_text, tuple): # 检查是否是 jsonify 错误响应
            return trip_text
        
                #AI生成的计划存进数据库
        db.update_trip(trip_id, raw_plan = trip_text)

        # ★ 根据行程文本生成每天的亮点/贴士
        daily_tips = generate_daily_tips(destination, days, trip_text)

        return jsonify({"trip": trip_text, "tripId": trip_id, "dailyTips": daily_tips})
    except Exception as e:
        print(f"[generate_trip error] {e}")
        return jsonify({"error": str(e)}), 500

# 保存行程到历史记录
@app.route('/api/trip/save', methods=['POST'])
def save_trip():
    try:
        data = request.json
        user_id = data.get('user_id')
        destination = data.get('dest') or data.get('destination', '')
        days = data.get('days', 1)
        budget = data.get('budget', 0)
        month = data.get('month', 1)
        companion = data.get('companion', '')
        preferences = data.get('preferences', []) or []
        preference_str = ','.join(preferences) if isinstance(preferences, list) else str(preferences)
        notes = data.get('notes', '')
        raw_plan = data.get('rawPlan') or data.get('trip') or data.get('tripText', '')

        if not user_id:
            return jsonify({"error": "未登录，请先登录"}), 401
        if not destination or not raw_plan:
            return jsonify({"error": "目的地和行程内容不能为空"}), 400

        trip_id = db.save_trip_record(
            user_id=user_id,
            destination=destination,
            days=days,
            budget=budget,
            month=month,
            companion=companion,
            preference=preference_str,
            notes=notes,
            raw_plan=raw_plan
        )
        return jsonify({"success": True, "tripId": trip_id, "message": "行程已保存"})
    except Exception as e:
        print(f"[save_trip error] {e}")
        return jsonify({"error": str(e)}), 500

# 保存手账到已有行程
@app.route('/api/trip/save-journal', methods=['POST'])
def save_journal():
    try:
        data = request.json
        trip_id = data.get('tripId')
        journal_data = data.get('journalData')  # dict or JSON string

        if not trip_id or not journal_data:
            return jsonify({"error": "行程ID和手账数据不能为空"}), 400

        journal_str = json.dumps(journal_data) if isinstance(journal_data, dict) else str(journal_data)
        db.save_journal_to_trip(trip_id, journal_str)
        return jsonify({"success": True, "message": "手账已保存到行程记录"})
    except Exception as e:
        print(f"[save_journal error] {e}")
        return jsonify({"error": str(e)}), 500

# 获取用户所有已保存的旅行记录
@app.route('/api/trip/list', methods=['POST'])
def list_trips():
    try:
        data = request.json
        user_id = data.get('user_id')
        if not user_id:
            return jsonify({"error": "未登录，请先登录"}), 401

        trips = db.get_user_saved_trips(user_id)
        return jsonify({"success": True, "trips": trips})
    except Exception as e:
        print(f"[list_trips error] {e}")
        return jsonify({"error": str(e)}), 500

# 删除一条行程记录
@app.route('/api/trip/delete', methods=['POST'])
def delete_trip():
    try:
        data = request.json
        trip_id = data.get('tripId')
        user_id = data.get('user_id')
        if not trip_id or not user_id:
            return jsonify({"error": "行程ID和用户ID不能为空"}), 400
        success = db.delete_trip(trip_id, user_id)
        if success:
            return jsonify({"success": True, "message": "行程已删除"})
        else:
            return jsonify({"success": False, "error": "删除失败，行程不存在或无权操作"}), 404
    except Exception as e:
        print(f"[delete_trip error] {e}")
        return jsonify({"error": str(e)}), 500

# TODO: 添加 /api/trip/adjust 路由
#此接口目前没有用到
@app.route('/api/trip/adjust', methods=['POST'])
def adjust_trip():
    data = request.json
    current_trip = data.get('currentTrip')
    adjustment_request = data.get('adjustmentRequest')

    if not current_trip or not adjustment_request:
        return jsonify({"error": "当前行程和调整请求是必填项"}), 400

    user_prompt = f"请根据以下行程：\n\n{current_trip}\n\n并结合我的调整要求：{adjustment_request}\n\n重新生成或优化行程。请直接返回优化后的行程内容。"
    messages = [
        {"role": "system", "content": "你是一个专业的旅行规划师,能够根据用户的需求和调整建议优化行程。要求:禁止使用表格、禁止使用Markdown格式的*号列表。用纯文字段落输出。"},
        {"role": "user", "content": user_prompt}
    ]
    adjusted_trip_text = call_llm(messages, max_tokens=800)
    if isinstance(adjusted_trip_text, tuple):
        return adjusted_trip_text
    return jsonify({"tripText": adjusted_trip_text})

@app.route('/api/journal/generate-full', methods=['POST'])
def generate_full_journal():
    data = request.json
    destination = data.get('destination')
    days = data.get('days')
    trip_text = data.get('tripText')
    style = data.get('style')
    photo_base64_list = data.get('photoBase64List') or []
    debug_log(
        "generate_full_journal.received",
        destination=destination,
        days=days,
        style=style,
        photo_count=len(photo_base64_list)
    )

    if not destination or not days or not trip_text or not style:
        debug_log("generate_full_journal.invalid_request")
        return jsonify({"error": "目的地、天数、行程内容和风格是必填项"}), 400
    
    

    photo_count = len(photo_base64_list) if photo_base64_list else min(max(int(days), 1), 3)
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            future_image = executor.submit(generate_background_image, destination, style)
            future_journal_data = executor.submit(generate_journal_data, destination, days, trip_text, photo_count)

            background_url = future_image.result()
            journal_data = future_journal_data.result()
            debug_log(
                "generate_full_journal.completed",
                background_url=bool(background_url),
                journal_title=journal_data.get("title") if isinstance(journal_data, dict) else None
            )

            if isinstance(journal_data, dict) and "error" in journal_data:
                debug_log("generate_full_journal.error", error=journal_data["error"])
                return jsonify(journal_data), 500

        return jsonify({"backgroundUrl": background_url, "journalData": journal_data})
    except Exception as exc:
        debug_log("generate_full_journal.exception", error=str(exc))
        return jsonify({"error": f"手账生成失败: {exc}"}), 500



# TODO: 添加 /api/chat 路由
@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        message = data.get('message')
        trip_context = data.get('tripContext') # 当前行程作为上下文

        if not message:
            return jsonify({"error": "聊天消息不能为空"}), 400

        system_prompt = "你是一个友好的旅行AI助手，能够回答旅行相关问题，并根据当前行程提供建议。如果你的建议可以直接应用到行程中，请返回一个JSON对象，包含'reply'和'apply'字段，'apply'字段以'📌 '开头，否则只包含'reply'字段。"
        
        if trip_context:
            system_prompt += f"当前行程：\n{trip_context}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message}
        ]

        response_content = call_llm(messages)
        if isinstance(response_content, tuple):
            return response_content
        
        try:
            # 尝试解析LLM返回的JSON，如果不是JSON，则作为纯文本回复
            parsed_response = json.loads(response_content)
            return jsonify(parsed_response)
        except json.JSONDecodeError:
            return jsonify({"reply": response_content, "apply": ""})
    except Exception as e:
        print(f"[chat error] {e}")
        return jsonify({"error": str(e)}), 500

# TODO: 添加 /api/budget 路由
#此接口目前没有用到
@app.route('/api/budget', methods=['POST'])
def analyze_budget():
    data = request.json
    trip_info = data.get('tripInfo')

    if not trip_info:
        return jsonify({"error": "行程信息是预算分析的必填项"}), 400

    user_prompt = f"请根据以下旅行行程信息，估算一个合理的旅行预算（包含交通、住宿、餐饮、景点门票等主要开销），并给出详细的估算依据和建议。行程信息：{trip_info['rawPlan']}。请直接返回预算分析结果。"
    messages = [
        {"role": "system", "content": "你是一个专业的旅行预算分析师，能够根据行程信息提供详细的预算估算和建议。"},
        {"role": "user", "content": user_prompt}
    ]
    budget_analysis = call_llm(messages)
    if isinstance(budget_analysis, tuple):
        return budget_analysis
    return jsonify({"budgetAnalysis": budget_analysis})


if __name__ == '__main__':
    app.run(port=5000)
