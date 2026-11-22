ROLE_ADMIN = "admin"
ROLE_USER = "user"

DEFAULT_USERS = [
    {
        "username": "admin",
        "password": "123456",
        "display_name": "系统管理员",
        "role": ROLE_ADMIN,
    },
    {
        "username": "user01",
        "password": "111111",
        "display_name": "普通用户",
        "role": ROLE_USER,
    },
]

CATEGORY_DATA = [
    {"category": "包", "category_en": "Bag"},
    {"category": "棉服", "category_en": "Padded Coat"},
    {"category": "短袖", "category_en": "T-Shirt"},
    {"category": "衬衫", "category_en": "Shirt"},
    {"category": "鞋子", "category_en": "Shoes"},
]

DEFAULT_INTRODUCE = "暂无该品类介绍"

CATEGORY_INTRODUCE = {
    "棉服": "保暖型外套，填充物多为羽绒或者棉花，适合低温冬季穿着，防风锁温。",
    "短袖": "短款上衣，面料轻薄透气，适合炎热天气日常穿搭。",
    "衬衫": "翻领正装/休闲上衣，版型挺括，可单穿也可内搭，适用场景丰富。",
    "鞋子": "足部穿戴单品，起到保护脚部、防滑以及穿搭装饰作用。",
    "包": "收纳配饰，可存放随身物品，兼具实用性与搭配装饰效果。",
}


def get_category_introduce(category: str) -> str:
    return CATEGORY_INTRODUCE.get(category, DEFAULT_INTRODUCE)
