"""WeChat's built-in smileys (小黄脸): the ``[捂脸]``-style codes in message text.

WeChat stores and sends a smiley as plain text, its code in square brackets, and every
client draws the picture when it shows the message. The code depends on the sender's
language: a Chinese client writes ``[捂脸]``, an English one ``[Facepalm]``, a Traditional
Chinese one ``[掩面]``, and all of them are drawn as the same picture. So:

* a received message may contain codes in any language: :func:`find` and :func:`normalize`
  recognise all of them;
* to send one, put its code in the text (``"[旺柴]"``); WeChat draws it for the reader.

The codes come from the client's own tables (4.1.13.29); ``look`` describes the current
picture in English, for whoever cannot see it.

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
    look: str                     # what the picture shows, and what it is usually meant as
    common: bool                  # in the current emoji panel (the others still render)

    @property
    def code(self) -> str:
        """What to put in a message: ``[捂脸]``."""
        return f"[{self.name}]"


# (name, aliases, look, common), in the client's own order: the classic set, then the newer ones.
_TABLE = (
    ('微笑', ('Smile',), 'a thin, narrow-eyed smile; these days often read as polite, perfunctory or sarcastic', True),
    ('撇嘴', ('Grimace',), 'mouth turned down: hurt or unimpressed', True),
    ('色', ('Drool',), 'heart eyes and drool: smitten', True),
    ('发呆', ('發呆', 'Scowl'), 'staring, mouth a small O: dazed', True),
    ('得意', ('CoolGuy',), 'black sunglasses and a grin: cool, smug', True),
    ('流泪', ('流淚', 'Sob'), 'two streams of tears running down: sad', True),
    ('害羞', ('Shy',), 'eyes closed, blushing, lips pressed in a smile: shy', True),
    ('闭嘴', ('閉嘴', 'Silent'), 'an X of tape over the mouth: not saying a word', True),
    ('睡', ('Sleep',), 'eyes closed with zzz: sleepy, asleep', True),
    ('大哭', ('Cry',), 'squeezed eyes, mouth wide open, tears flying both ways: bawling', True),
    ('尴尬', ('尷尬', 'Awkward'), 'whole face flushed red and sweating: embarrassed', True),
    ('发怒', ('發怒', 'Angry'), 'red face, eyebrows up in a V: angry', True),
    ('调皮', ('調皮', 'Tongue'), 'winking with the tongue out: cheeky', True),
    ('呲牙', ('Grin',), 'a wide grin showing both rows of teeth', True),
    ('惊讶', ('驚訝', 'Surprise'), 'wide eyes, open mouth: surprised', True),
    ('难过', ('難過', 'Frown'), 'drooping brows, mouth turned down: sad', True),
    ('酷', ('Ruthless',), 'acting cool', False),
    ('冷汗', ('Blush',), 'a cold sweat on the forehead: nervous, awkward', False),
    ('抓狂', ('Scream',), 'squeezed eyes, gritted grin, sweating: losing it', True),
    ('吐', ('Puke',), 'green face about to throw up: disgusted', True),
    ('偷笑', ('Chuckle',), 'hand over the mouth, giggling', True),
    ('愉快', ('Joyful',), 'narrowed eyes, rosy cheeks, a happy smile', True),
    ('白眼', ('Slight',), 'eyes rolled up: eye-roll', True),
    ('傲慢', ('Smug',), 'side-eye and a curled lip: looking down on someone', True),
    ('饥饿', ('饑餓', 'Hungry'), 'hungry', False),
    ('困', ('累', 'Drowsy'), 'heavy half-closed eyelids: sleepy', True),
    ('惊恐', ('驚恐', 'Panic'), 'red face, knitted brows, sweating: scared', True),
    ('流汗', ('Sweat',), 'sweating: speechless', False),
    ('憨笑', ('大笑', 'Laugh'), 'a goofy open grin', True),
    ('悠闲', ('悠閑', 'Commando'), 'wearing a green army helmet, unbothered', True),
    ('奋斗', ('奮鬥', 'Determined'), 'headband and a raised fist: going all out', False),
    ('咒骂', ('咒罵', 'Scold'), 'crying and cursing at once', True),
    ('疑问', ('疑問', 'Shocked'), 'head tilted, a question mark above it', True),
    ('嘘', ('噓', 'Shhh'), 'finger to the lips: shh', True),
    ('晕', ('暈', 'Dizzy'), 'spiral eyes: dizzy', True),
    ('疯了', ('瘋了', 'Tormented'), 'driven crazy', False),
    ('衰', ('Toasted',), 'a black face dripping sweat: out of luck', True),
    ('骷髅', ('骷髏頭', 'Skull'), 'a white skull: "I\'m dead"', True),
    ('敲打', ('Hammer',), 'getting whacked on the head with a frying pan', True),
    ('再见', ('再見', 'Wave', 'Bye'), 'waving goodbye', True),
    ('擦汗', ('Speechless',), 'side-eye, sweat drop, wiping the forehead: speechless, or relieved', True),
    ('抠鼻', ('摳鼻', 'NosePick'), "picking its nose: couldn't care less", True),
    ('鼓掌', ('Clap',), 'clapping hands', True),
    ('糗大了', ('羞辱', 'Shame'), 'so embarrassing', False),
    ('坏笑', ('壞笑', 'Trick'), 'a toothy mischievous grin', True),
    ('左哼哼', ('Bah！L',), 'mouth pushed to one side, huffing: not convinced', False),
    ('右哼哼', ('Bah！R',), 'mouth pushed to one side, huffing: not convinced', True),
    ('哈欠', ('Yawn',), 'yawning', False),
    ('鄙视', ('鄙視', 'Pooh-pooh'), 'a contemptuous side-eye', True),
    ('委屈', ('Shrunken',), 'fists clenched, lips pouting: feeling wronged', True),
    ('快哭了', ('TearingUp',), 'knitted brows, eyes welling up: about to cry', True),
    ('阴险', ('陰險', 'Sly'), 'narrowed eyes and a sly grin: scheming', True),
    ('亲亲', ('親親', 'Kiss'), 'puckered lips: a kiss', True),
    ('吓', ('嚇', 'Wrath'), 'startled', False),
    ('可怜', ('可憐', 'Whimper'), 'big watery eyes: puppy-eyed, pitiful', True),
    ('菜刀', ('Cleaver',), 'a cleaver', True),
    ('西瓜', ('Watermelon',), 'a slice of watermelon', False),
    ('啤酒', ('Beer',), 'a foaming mug of beer', True),
    ('篮球', ('籃球', 'Basketball'), 'a basketball', False),
    ('乒乓', ('PingPong',), 'ping-pong', False),
    ('咖啡', ('Coffee',), 'a cup of coffee', True),
    ('饭', ('飯', 'Rice'), 'a bowl of rice', False),
    ('猪头', ('豬頭', 'Pig'), "a pink pig's head", True),
    ('玫瑰', ('Rose',), 'a red rose', True),
    ('凋谢', ('枯萎', 'Wilt'), 'a wilted rose', True),
    ('嘴唇', ('Lips',), 'red lips', True),
    ('爱心', ('愛心', 'Heart'), 'a pink heart', True),
    ('心碎', ('BrokenHeart',), 'a cracked grey heart', True),
    ('蛋糕', ('Cake',), 'a birthday cake with candles', True),
    ('闪电', ('閃電', 'Lightning'), 'a lightning bolt', False),
    ('炸弹', ('炸彈', 'Bomb'), 'a black bomb with a lit fuse', True),
    ('刀', ('Dagger',), 'a knife', False),
    ('足球', ('Soccer',), 'a football', False),
    ('瓢虫', ('甲蟲', 'Ladybug'), 'a ladybug', False),
    ('便便', ('Poop',), 'a pile of poop', True),
    ('月亮', ('Moon',), 'a crescent moon in the night sky', True),
    ('太阳', ('太陽', 'Sun'), 'a smiling sun', True),
    ('礼物', ('禮物', 'Gift', 'gift'), 'a gift box with a ribbon', True),
    ('拥抱', ('擁抱', 'Hug'), 'a little figure in green with open arms: a hug', True),
    ('强', ('強', 'ThumbsUp'), 'thumbs up', True),
    ('弱', ('ThumbsDown',), 'thumbs down', True),
    ('握手', ('Shake',), 'two hands shaking', True),
    ('胜利', ('勝利', 'Peace'), 'a V sign', True),
    ('抱拳', ('Fight', 'Salute'), 'fist-in-palm salute: thanks, respect, please', True),
    ('勾引', ('Beckon',), 'a beckoning finger: come here', True),
    ('拳头', ('拳頭', 'Fist'), 'a clenched fist', True),
    ('差劲', ('差勁', 'Pinky'), 'a raised little finger: lousy', False),
    ('爱你', ('愛你', 'RockOn'), 'the rock-on hand: love you', False),
    ('NO', ('Nuh-uh',), 'a wagging finger: no', False),
    ('OK', (), 'an OK hand', True),
    ('爱情', ('愛情', 'InLove'), 'love', False),
    ('飞吻', ('飛吻', 'Blowkiss'), 'blowing a kiss', False),
    ('跳跳', ('Waddle',), 'the QQ penguin hopping', True),
    ('发抖', ('發抖', 'Tremble'), 'the QQ penguin shivering', True),
    ('怄火', ('噴火', 'Aaagh!'), 'fuming', False),
    ('转圈', ('轉圈', 'Twirl'), 'the QQ penguin spinning', True),
    ('磕头', ('磕頭', 'Kotow'), 'kowtowing', False),
    ('回头', ('回頭', 'Dramatic'), 'looking back', False),
    ('跳绳', ('跳繩', 'JumpRope'), 'jumping rope', False),
    ('投降', ('Surrender',), 'hands up: surrender', False),
    ('激动', ('激動', 'Hooray'), 'excited', False),
    ('乱舞', ('亂舞', 'Meditate'), 'dancing wildly', False),
    ('献吻', ('獻吻', 'Smooch'), 'offering a kiss', False),
    ('左太极', ('左太極', 'TaiChi L'), 'tai chi', False),
    ('右太极', ('右太極', 'TaiChi R'), 'tai chi', False),
    ('奸笑', ('Smirk',), 'raised eyebrow, side-eye, sly grin', True),
    ('嘿哈', ('Hey', '吼嘿'), 'a hand thrown out, grinning: hey-ha', True),
    ('捂脸', ('Facepalm', '掩面'), 'a hand over the face, grinning with tears: laughing and helpless at once, not plain crying', True),
    ('机智', ('Smart', '機智'), 'hand on the chin, eyebrow raised: "clever me"', True),
    ('茶', ('Tea',), 'a cup of hot tea', False),
    ('红包', ('Packet',), 'a red packet', True),
    ('蜡烛', ('Candle', '蠟燭'), 'a lit red candle', False),
    ('耶', ('Yeah!', '歐耶'), 'grinning with a V sign: yay', True),
    ('皱眉', ('Concerned', '皺眉'), 'a darker face, brows knitted, eyes shut, lips pressed: worried', True),
    ('囧', ('Blush',), 'red face, slanted brows, tiny mouth: awkward', True),
    ('鸡', ('Chick', '小雞'), 'a yellow chick', False),
    ('福', ('Blessing',), 'the character 福 (luck) on a red diamond', True),
    ('發', ('Rich',), 'the 發 mahjong tile: get rich', True),
    ('小狗', ('Pup',), 'a little white dog', False),
    ('吃瓜', ('Onlooker', '吃西瓜'), 'munching watermelon with eyes sliding sideways: watching the drama', True),
    ('加油', ('GoForIt',), 'red headband and a raised fist: go for it', True),
    ('汗', ('Sweats',), 'blank face, one drop of sweat: speechless', True),
    ('天啊', ('OMG',), 'hands to the mouth, eyes wide: OMG', True),
    ('Emm', ('一言難盡',), 'eyes drifting, lips pursed: hmm, thinking, not quite agreeing', True),
    ('社会社会', ('Respect', '失敬失敬'), 'smirking side-eye with an OK sign: respect, street-smart', True),
    ('旺柴', ('Doge',), "a yellow shiba dog's head with a smug narrow-eyed grin: teasing, just kidding", True),
    ('好的', ('NoProb',), 'okay, no problem', True),
    ('打脸', ('MyBad', '打臉'), 'a hand slapping its own face: proven wrong', True),
    ('哇', ('Wow',), 'starry eyes, mouth wide open: wow', True),
    ('加油加油', ('KeepFighting', '加油！'), 'headband and a raised fist: keep going', False),
    ('翻白眼', ('Boring',), 'eyes rolled to one side: bored eye-roll', True),
    ('666', ('Awesome',), '"666" above its head, hand on the chin: awesome', True),
    ('让我看看', ('LetMeSee', '讓我看看'), 'fingers spread over the eyes, peeking: let me see', True),
    ('叹气', ('Sigh', '嘆息'), 'eyes closed, puffing out a breath: a sigh', True),
    ('苦涩', ('Hurt', '難受'), 'grinning while two streams of tears run: smiling through the pain', True),
    ('裂开', ('Broken', '崩潰'), "a crack splitting the face: I'm broken", True),
    ('脸红', ('Flushed', '臉紅'), 'wide eyes, face bright red: flushed', True),
    ('笑脸', ('Happy', '笑臉'), 'a big happy grin', True),
    ('破涕为笑', ('Lol', '破涕為笑'), 'laughing to tears', True),
    ('烟花', ('Fireworks', '煙花'), 'colourful fireworks', True),
    ('庆祝', ('Party', '慶祝'), 'a party popper shooting streamers', True),
    ('恐惧', ('Terror', '恐懼'), 'hands on the cheeks, screaming: terrified', True),
    ('无语', ('Duh', '無語'), 'eyes rolled skyward: speechless', True),
    ('失望', ('LetDown',), 'downcast eyes, mouth turned down: let down', True),
    ('生病', ('Sick',), 'wearing a white face mask: sick', True),
    ('合十', ('Worship',), 'palms pressed together: please, thank you', True),
    ('爆竹', ('Firecracker',), 'a string of lit firecrackers', True),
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
