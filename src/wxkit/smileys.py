"""WeChat's built-in smileys (小黄脸): the ``[捂脸]``-style codes in message text.

WeChat stores and sends a smiley as plain text, its code in square brackets, and every
client draws the picture when it shows the message. The code depends on the sender's
language: a Chinese client writes ``[捂脸]``, an English one ``[Facepalm]``, a Traditional
Chinese one ``[掩面]``, and all of them are drawn as the same picture. So:

* a received message may contain codes in any language: :func:`find` and :func:`normalize`
  recognise all of them;
* to send one, put its code in the text (``"[旺柴]"``); WeChat draws it for the reader.

The codes come from the client's own tables (4.1.13.29); ``look`` (Chinese) and ``look_en``
describe the current picture, for whoever cannot see it.

>>> smiley("[Facepalm]").name
'捂脸'
>>> normalize("ok[Facepalm]")
'ok[捂脸]'
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Smiley:
    name: str                     # the simplified-Chinese code without brackets: "捂脸"
    aliases: tuple[str, ...]      # the same smiley in other languages: "Facepalm", "摀臉"…
    look: str                     # what the picture shows and how it is usually meant, in Chinese
    look_en: str                  # the same in English
    common: bool                  # in the current emoji panel (the others still render)

    @property
    def code(self) -> str:
        """What to put in a message: ``[捂脸]``."""
        return f"[{self.name}]"


# (name, aliases, look, look_en, common), in the client's own order: the classic set, then the newer ones.
_TABLE = (
    ('微笑', ('Smile',), '眯眼淡淡一笑；现在常被当成客套、敷衍或阴阳怪气', 'a thin, narrow-eyed smile; these days often read as polite, perfunctory or sarcastic', True),
    ('撇嘴', ('Grimace',), '嘴角往下撇，委屈、不屑', 'mouth turned down: hurt or unimpressed', True),
    ('色', ('Drool',), '两眼变成爱心、流口水，花痴', 'heart eyes and drool: smitten', True),
    ('发呆', ('發呆', 'Scowl'), '瞪着眼、嘴张成小圆，愣住了', 'staring, mouth a small O: dazed', True),
    ('得意', ('CoolGuy',), '戴黑墨镜咧嘴笑，酷、得意', 'black sunglasses and a grin: cool, smug', True),
    ('流泪', ('流淚', 'Sob'), '两行眼泪像面条一样往下淌，伤心', 'two streams of tears running down: sad', True),
    ('害羞', ('Shy',), '闭着眼红着脸抿嘴笑', 'eyes closed, blushing, lips pressed in a smile: shy', True),
    ('闭嘴', ('閉嘴', 'Silent'), '嘴上贴着叉形胶布，不说了', 'an X of tape over the mouth: not saying a word', True),
    ('睡', ('Sleep',), '闭眼头上冒 zzz，困了、睡了', 'eyes closed with zzz: sleepy, asleep', True),
    ('大哭', ('Cry',), '眯眼张大嘴嚎哭，眼泪往两边飙', 'squeezed eyes, mouth wide open, tears flying both ways: bawling', True),
    ('尴尬', ('尷尬', 'Awkward'), '整张脸涨得通红、冒汗', 'whole face flushed red and sweating: embarrassed', True),
    ('发怒', ('發怒', 'Angry'), '红脸竖眉，生气', 'red face, eyebrows up in a V: angry', True),
    ('调皮', ('調皮', 'Tongue'), '眨一只眼吐舌头', 'winking with the tongue out: cheeky', True),
    ('呲牙', ('Grin',), '咧嘴露出两排牙傻笑', 'a wide grin showing both rows of teeth', True),
    ('惊讶', ('驚訝', 'Surprise'), '瞪眼张嘴，吃惊', 'wide eyes, open mouth: surprised', True),
    ('难过', ('難過', 'Frown'), '眉毛耷拉、嘴角向下', 'drooping brows, mouth turned down: sad', True),
    ('酷', ('Ruthless',), '耍酷', 'acting cool', False),
    ('冷汗', ('Blush',), '额头挂着冷汗，紧张、尴尬', 'a cold sweat on the forehead: nervous, awkward', False),
    ('抓狂', ('Scream',), '眯眼咧嘴满头汗，快崩溃了', 'squeezed eyes, gritted grin, sweating: losing it', True),
    ('吐', ('Puke',), '脸发绿要吐了，恶心', 'green face about to throw up: disgusted', True),
    ('偷笑', ('Chuckle',), '用手捂着嘴偷笑', 'hand over the mouth, giggling', True),
    ('愉快', ('Joyful',), '眯眼红脸开心地笑', 'narrowed eyes, rosy cheeks, a happy smile', True),
    ('白眼', ('Slight',), '眼珠往上翻，翻白眼', 'eyes rolled up: eye-roll', True),
    ('傲慢', ('Smug',), '斜眼撇嘴，瞧不上', 'side-eye and a curled lip: looking down on someone', True),
    ('饥饿', ('饑餓', 'Hungry'), '饿了', 'hungry', False),
    ('困', ('累', 'Drowsy'), '眼皮耷拉半睁着眼，困', 'heavy half-closed eyelids: sleepy', True),
    ('惊恐', ('驚恐', 'Panic'), '红脸皱眉冒汗，吓坏了', 'red face, knitted brows, sweating: scared', True),
    ('流汗', ('Sweat',), '流汗，无语', 'sweating: speechless', False),
    ('憨笑', ('大笑', 'Laugh'), '咧嘴傻乎乎地笑', 'a goofy open grin', True),
    ('悠闲', ('悠閑', 'Commando'), '戴着绿色钢盔，一脸淡定', 'wearing a green army helmet, unbothered', True),
    ('奋斗', ('奮鬥', 'Determined'), '绑着头带握拳，拼了', 'headband and a raised fist: going all out', False),
    ('咒骂', ('咒罵', 'Scold'), '气得边哭边骂', 'crying and cursing at once', True),
    ('疑问', ('疑問', 'Shocked'), '歪着头，头顶一个问号', 'head tilted, a question mark above it', True),
    ('嘘', ('噓', 'Shhh'), '食指竖在嘴前，嘘', 'finger to the lips: shh', True),
    ('晕', ('暈', 'Dizzy'), '两眼转圈圈，晕了', 'spiral eyes: dizzy', True),
    ('疯了', ('瘋了', 'Tormented'), '被折磨疯了', 'driven crazy', False),
    ('衰', ('Toasted',), '黑脸挂着汗，倒霉', 'a black face dripping sweat: out of luck', True),
    ('骷髅', ('骷髏頭', 'Skull'), '白色骷髅头，“我死了”', 'a white skull: "I\'m dead"', True),
    ('敲打', ('Hammer',), '头上挨了一平底锅', 'getting whacked on the head with a frying pan', True),
    ('再见', ('再見', 'Wave', 'Bye'), '挥手再见', 'waving goodbye', True),
    ('擦汗', ('Speechless',), '斜眼冒汗、抬手擦汗，无语或松口气', 'side-eye, sweat drop, wiping the forehead: speechless, or relieved', True),
    ('抠鼻', ('摳鼻', 'NosePick'), '用手指抠鼻孔，满不在乎', "picking its nose: couldn't care less", True),
    ('鼓掌', ('Clap',), '双手鼓掌', 'clapping hands', True),
    ('糗大了', ('羞辱', 'Shame'), '出糗了', 'so embarrassing', False),
    ('坏笑', ('壞笑', 'Trick'), '咧嘴露牙坏笑', 'a toothy mischievous grin', True),
    ('左哼哼', ('Bah！L',), '嘴歪向一边哼一声，不服', 'mouth pushed to one side, huffing: not convinced', False),
    ('右哼哼', ('Bah！R',), '嘴歪向一边哼一声，不服', 'mouth pushed to one side, huffing: not convinced', True),
    ('哈欠', ('Yawn',), '打哈欠', 'yawning', False),
    ('鄙视', ('鄙視', 'Pooh-pooh'), '斜眼鄙视', 'a contemptuous side-eye', True),
    ('委屈', ('Shrunken',), '两手攥拳、撅着嘴，委屈', 'fists clenched, lips pouting: feeling wronged', True),
    ('快哭了', ('TearingUp',), '皱着眉、眼眶含泪，快哭了', 'knitted brows, eyes welling up: about to cry', True),
    ('阴险', ('陰險', 'Sly'), '眯眼咧嘴，奸诈地笑', 'narrowed eyes and a sly grin: scheming', True),
    ('亲亲', ('親親', 'Kiss'), '嘟嘴亲一个', 'puckered lips: a kiss', True),
    ('吓', ('嚇', 'Wrath'), '吓一跳', 'startled', False),
    ('可怜', ('可憐', 'Whimper'), '眼睛水汪汪含着泪，可怜巴巴', 'big watery eyes: puppy-eyed, pitiful', True),
    ('菜刀', ('Cleaver',), '一把菜刀', 'a cleaver', True),
    ('西瓜', ('Watermelon',), '一块西瓜', 'a slice of watermelon', False),
    ('啤酒', ('Beer',), '一大杯冒泡的啤酒', 'a foaming mug of beer', True),
    ('篮球', ('籃球', 'Basketball'), '一个篮球', 'a basketball', False),
    ('乒乓', ('PingPong',), '乒乓球', 'ping-pong', False),
    ('咖啡', ('Coffee',), '一杯咖啡', 'a cup of coffee', True),
    ('饭', ('飯', 'Rice'), '一碗饭', 'a bowl of rice', False),
    ('猪头', ('豬頭', 'Pig'), '粉色猪头', "a pink pig's head", True),
    ('玫瑰', ('Rose',), '一支红玫瑰', 'a red rose', True),
    ('凋谢', ('枯萎', 'Wilt'), '一支蔫掉的玫瑰', 'a wilted rose', True),
    ('嘴唇', ('Lips',), '一张红嘴唇', 'red lips', True),
    ('爱心', ('愛心', 'Heart'), '一颗粉红色的心', 'a pink heart', True),
    ('心碎', ('BrokenHeart',), '一颗裂开的灰色的心', 'a cracked grey heart', True),
    ('蛋糕', ('Cake',), '插着蜡烛的生日蛋糕', 'a birthday cake with candles', True),
    ('闪电', ('閃電', 'Lightning'), '一道闪电', 'a lightning bolt', False),
    ('炸弹', ('炸彈', 'Bomb'), '冒火星的黑色炸弹', 'a black bomb with a lit fuse', True),
    ('刀', ('Dagger',), '一把刀', 'a knife', False),
    ('足球', ('Soccer',), '一个足球', 'a football', False),
    ('瓢虫', ('甲蟲', 'Ladybug'), '一只瓢虫', 'a ladybug', False),
    ('便便', ('Poop',), '一坨便便', 'a pile of poop', True),
    ('月亮', ('Moon',), '夜空里的弯月', 'a crescent moon in the night sky', True),
    ('太阳', ('太陽', 'Sun'), '带笑脸的太阳', 'a smiling sun', True),
    ('礼物', ('禮物', 'Gift', 'gift'), '系着丝带的礼物盒', 'a gift box with a ribbon', True),
    ('拥抱', ('擁抱', 'Hug'), '穿绿衣服的小人张开双臂，抱抱', 'a little figure in green with open arms: a hug', True),
    ('强', ('強', 'ThumbsUp'), '竖大拇指，赞', 'thumbs up', True),
    ('弱', ('ThumbsDown',), '大拇指朝下，差', 'thumbs down', True),
    ('握手', ('Shake',), '两只手握在一起', 'two hands shaking', True),
    ('胜利', ('勝利', 'Peace'), '比个 V', 'a V sign', True),
    ('抱拳', ('Fight', 'Salute'), '抱拳作揖：谢谢、佩服、拜托', 'fist-in-palm salute: thanks, respect, please', True),
    ('勾引', ('Beckon',), '勾手指，过来', 'a beckoning finger: come here', True),
    ('拳头', ('拳頭', 'Fist'), '握紧的拳头', 'a clenched fist', True),
    ('差劲', ('差勁', 'Pinky'), '伸出小指，差劲', 'a raised little finger: lousy', False),
    ('爱你', ('愛你', 'RockOn'), '比摇滚手势，爱你', 'the rock-on hand: love you', False),
    ('NO', ('Nuh-uh',), '摆手指，不行', 'a wagging finger: no', False),
    ('OK', (), 'OK 手势', 'an OK hand', True),
    ('爱情', ('愛情', 'InLove'), '爱情', 'love', False),
    ('飞吻', ('飛吻', 'Blowkiss'), '飞吻', 'blowing a kiss', False),
    ('跳跳', ('Waddle',), 'QQ 企鹅蹦蹦跳跳', 'the QQ penguin hopping', True),
    ('发抖', ('發抖', 'Tremble'), 'QQ 企鹅瑟瑟发抖', 'the QQ penguin shivering', True),
    ('怄火', ('噴火', 'Aaagh!'), '憋着火', 'fuming', False),
    ('转圈', ('轉圈', 'Twirl'), 'QQ 企鹅转圈圈', 'the QQ penguin spinning', True),
    ('磕头', ('磕頭', 'Kotow'), '磕头', 'kowtowing', False),
    ('回头', ('回頭', 'Dramatic'), '回头', 'looking back', False),
    ('跳绳', ('跳繩', 'JumpRope'), '跳绳', 'jumping rope', False),
    ('投降', ('Surrender',), '举手投降', 'hands up: surrender', False),
    ('激动', ('激動', 'Hooray'), '激动', 'excited', False),
    ('乱舞', ('亂舞', 'Meditate'), '手舞足蹈', 'dancing wildly', False),
    ('献吻', ('獻吻', 'Smooch'), '献上一吻', 'offering a kiss', False),
    ('左太极', ('左太極', 'TaiChi L'), '打太极', 'tai chi', False),
    ('右太极', ('右太極', 'TaiChi R'), '打太极', 'tai chi', False),
    ('奸笑', ('Smirk',), '挑眉斜眼、咧嘴坏笑', 'raised eyebrow, side-eye, sly grin', True),
    ('嘿哈', ('Hey', '吼嘿'), '抬手比划，嘿嘿哈哈', 'a hand thrown out, grinning: hey-ha', True),
    ('捂脸', ('Facepalm', '掩面'), '一只手捂着脸、咧嘴笑出了眼泪：又好笑又无奈，不是单纯的哭', 'a hand over the face, grinning with tears: laughing and helpless at once, not plain crying', True),
    ('机智', ('Smart', '機智'), '手托下巴挑眉，自认聪明', 'hand on the chin, eyebrow raised: "clever me"', True),
    ('茶', ('Tea',), '一杯热茶', 'a cup of hot tea', False),
    ('红包', ('Packet',), '一个红包', 'a red packet', True),
    ('蜡烛', ('Candle', '蠟燭'), '一根点着的红蜡烛', 'a lit red candle', False),
    ('耶', ('Yeah!', '歐耶'), '咧嘴笑着比剪刀手', 'grinning with a V sign: yay', True),
    ('皱眉', ('Concerned', '皺眉'), '深色的脸、皱眉闭眼抿嘴，发愁', 'a darker face, brows knitted, eyes shut, lips pressed: worried', True),
    ('囧', ('Blush',), '红脸八字眉、小嘴巴，窘', 'red face, slanted brows, tiny mouth: awkward', True),
    ('鸡', ('Chick', '小雞'), '一只黄色小鸡', 'a yellow chick', False),
    ('福', ('Blessing',), '红色菱形的“福”字', 'the character 福 (luck) on a red diamond', True),
    ('發', ('Rich',), '麻将牌“發”，发财', 'the 發 mahjong tile: get rich', True),
    ('小狗', ('Pup',), '一只白色小狗', 'a little white dog', False),
    ('吃瓜', ('Onlooker', '吃西瓜'), '啃着西瓜、眼睛往旁边瞟，看热闹', 'munching watermelon with eyes sliding sideways: watching the drama', True),
    ('加油', ('GoForIt',), '绑红头带握拳，加油', 'red headband and a raised fist: go for it', True),
    ('汗', ('Sweats',), '面无表情、额头一滴汗，无语', 'blank face, one drop of sweat: speechless', True),
    ('天啊', ('OMG',), '捂着嘴瞪大眼，震惊', 'hands to the mouth, eyes wide: OMG', True),
    ('Emm', ('一言難盡',), '眼神飘忽、欲言又止，在想或不太认同', 'eyes drifting, lips pursed: hmm, thinking, not quite agreeing', True),
    ('社会社会', ('Respect', '失敬失敬'), '斜眼笑着比 OK，社会、服气', 'smirking side-eye with an OK sign: respect, street-smart', True),
    ('旺柴', ('Doge',), '黄色柴犬狗头，眯眼贱笑，调侃、开玩笑', "a yellow shiba dog's head with a smug narrow-eyed grin: teasing, just kidding", True),
    ('好的', ('NoProb',), '好的、没问题', 'okay, no problem', True),
    ('打脸', ('MyBad', '打臉'), '一只手拍在自己脸上，被打脸', 'a hand slapping its own face: proven wrong', True),
    ('哇', ('Wow',), '星星眼张大嘴，哇', 'starry eyes, mouth wide open: wow', True),
    ('加油加油', ('KeepFighting', '加油！'), '绑头带握拳，加油加油', 'headband and a raised fist: keep going', False),
    ('翻白眼', ('Boring',), '眼珠斜到一边，翻白眼', 'eyes rolled to one side: bored eye-roll', True),
    ('666', ('Awesome',), '头顶“666”、手托下巴，厉害', '"666" above its head, hand on the chin: awesome', True),
    ('让我看看', ('LetMeSee', '讓我看看'), '手指张开挡在眼前偷看', 'fingers spread over the eyes, peeking: let me see', True),
    ('叹气', ('Sigh', '嘆息'), '闭眼呼出一口气，叹气', 'eyes closed, puffing out a breath: a sigh', True),
    ('苦涩', ('Hurt', '難受'), '咧着嘴笑但两行眼泪在流，笑着心酸', 'grinning while two streams of tears run: smiling through the pain', True),
    ('裂开', ('Broken', '崩潰'), '脸上裂了一道缝，心态崩了', "a crack splitting the face: I'm broken", True),
    ('脸红', ('Flushed', '臉紅'), '瞪着眼脸通红', 'wide eyes, face bright red: flushed', True),
    ('笑脸', ('Happy', '笑臉'), '咧嘴开心地笑', 'a big happy grin', True),
    ('破涕为笑', ('Lol', '破涕為笑'), '笑出了眼泪', 'laughing to tears', True),
    ('烟花', ('Fireworks', '煙花'), '彩色烟花', 'colourful fireworks', True),
    ('庆祝', ('Party', '慶祝'), '喷彩带的礼花筒', 'a party popper shooting streamers', True),
    ('恐惧', ('Terror', '恐懼'), '双手捧脸尖叫，吓坏了', 'hands on the cheeks, screaming: terrified', True),
    ('无语', ('Duh', '無語'), '眼睛望天，无语', 'eyes rolled skyward: speechless', True),
    ('失望', ('LetDown',), '垂着眼、嘴角向下，失望', 'downcast eyes, mouth turned down: let down', True),
    ('生病', ('Sick',), '戴着白口罩，生病了', 'wearing a white face mask: sick', True),
    ('合十', ('Worship',), '双手合十：拜托、感谢', 'palms pressed together: please, thank you', True),
    ('爆竹', ('Firecracker',), '一串点着的鞭炮', 'a string of lit firecrackers', True),
)

SMILEYS: tuple[Smiley, ...] = tuple(Smiley(*row) for row in _TABLE)

_BY_CODE: dict[str, Smiley] = {}
for _s in SMILEYS:
    for _name in (_s.name, *_s.aliases):
        _BY_CODE.setdefault(_name, _s)

# Longest first; codes match exactly, as WeChat matches them ("[ok]" is just text).
_CODE = re.compile(r"\[(" + "|".join(re.escape(n) for n in sorted(_BY_CODE, key=len, reverse=True)) + r")\]")


def smiley(code: str) -> Smiley | None:
    """The smiley for ``"[Facepalm]"``, ``"Facepalm"``, ``"[捂脸]"`` or ``"捂脸"``; None if unknown."""
    name = code.strip()
    if name.startswith("[") and name.endswith("]"):
        name = name[1:-1]
    return _BY_CODE.get(name)


def find(text: str) -> list[tuple[int, int, Smiley]]:
    """Every smiley code in ``text``: ``(start, end, smiley)``."""
    return [(m.start(), m.end(), _BY_CODE[m.group(1)]) for m in _CODE.finditer(text or "")]


def normalize(text: str) -> str:
    """Rewrite every smiley code in its simplified-Chinese form (``[Facepalm]`` → ``[捂脸]``)."""
    return _CODE.sub(lambda m: _BY_CODE[m.group(1)].code, text or "")


def strip(text: str) -> str:
    """``text`` without its smiley codes (to tell a message that is only smileys)."""
    return _CODE.sub("", text or "")


__all__ = ["Smiley", "SMILEYS", "smiley", "find", "normalize", "strip"]
