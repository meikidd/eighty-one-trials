#!/usr/bin/env python3
"""P5 audio: every sound the game makes (ElevenLabs sound-effects v3) and its one background tune (ElevenLabs music v2.5).

    python3 tools/make_sfx_spec.py   -> tools/specs/sfx.json  (one job per variant)
                                     -> art-src/audio/sfx.json (the catalogue: group, Chinese name, what plays it)

Each sound gets 2 or 3 takes of the same prompt (the model never answers the same way twice), so the game can pick one
at random; the ambience beds are seamless loops. The background tune ("西行路上", picked by the user from four
directions) plays without a break from the level select through every level, so it comes as three full-length takes
to choose from; tools/audio.py turns the chosen one into a seamless loop. Takes land in art-src/audio/raw/<id>_<letter>.mp3, then
tools/audio.py trims and evens out their loudness for the review page (art-src/review/sfx.html).
Every prompt describes the sound itself; none names or imitates an existing work.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENDPOINT = "elevenlabs/sound-effects/v3"
MUSIC_ENDPOINT = "elevenlabs/music/v2.5"
FX = ", isolated game sound effect"

GROUPS = [
    ("music", "背景音乐"),
    ("towers", "塔"),
    ("enemies", "妖怪"),
    ("bosses", "Boss"),
    ("spells", "法术"),
    ("economy", "建造与波次"),
    ("ui", "界面"),
    ("ending", "结局"),
    ("ambience", "环境（循环）"),
]

# (id, group, Chinese name, what plays it, takes, seconds, prompt[, extra input])
SOUNDS = [
    # towers
    ("wukong-swing", "towers", "金箍棒破风", "悟空出手（strike wukong）", 3, 0.6,
     "Fast heavy staff swung through the air, one sharp whoosh, martial arts" + FX),
    ("wukong-hit", "towers", "金箍棒命中", "悟空打中妖怪", 3, 0.6,
     "Heavy iron-capped staff striking a creature, solid punchy thud with a short metallic ring" + FX),
    ("bajie-rake", "towers", "钉耙砸击", "八戒出手（三级横扫也用它）", 3, 0.8,
     "Heavy nine-toothed iron rake smashing down into the ground, crunchy earthy impact with a metal clang" + FX),
    ("soldier-clash", "towers", "天兵交战", "八戒的兵和妖怪近身厮杀", 3, 0.6,
     "Quick sword clash, bright metal on metal clang, short and crisp, ancient battle" + FX),
    ("soldier-fall", "towers", "天兵倒下", "八戒的兵倒下（fall）", 2, 0.8,
     "Light armored soldier collapsing onto dirt, cloth and lacquered armor rattle, soft body fall, no voice" + FX),
    ("bajie-fall", "towers", "八戒倒下", "八戒本人倒下（fall hero）", 2, 1.2,
     "Big chubby pig-man tumbling to the ground with a comic surprised pig snort and a heavy cartoon thud" + FX),
    ("shaseng-throw", "towers", "宝杖出手", "沙僧掷出宝杖（新的一杖出手）", 2, 0.7,
     "Heavy monk's staff hurled through the air, deep spinning whoosh" + FX),
    ("shaseng-boom", "towers", "宝杖震地", "宝杖落地范围伤害（boom）", 3, 1.0,
     "Heavy staff slamming into the ground, deep earth-shaking thump with a burst of scattering sand and pebbles" + FX),
    ("shaseng-sand", "towers", "流沙", "沙僧二、三级宝杖落地留下的流沙", 2, 1.5,
     "Swirling quicksand, dry sand hissing and pouring in a vortex, granular rushing texture" + FX),
    ("dragon-roar", "towers", "龙吟", "白龙马建成或升级", 2, 1.8,
     "Majestic Chinese dragon roar, a deep resonant rumbling cry with a watery echo, mythical" + FX),
    ("dragon-jet", "towers", "水柱喷射", "白龙马出手（strike dragon）", 3, 0.8,
     "Powerful jet of water blasting out in a short burst, pressurized spray whoosh" + FX),
    ("water-hit", "towers", "水箭命中", "水柱打中妖怪", 3, 0.6,
     "Water bolt splashing against a creature, crisp wet splash impact with droplets" + FX),
    ("reveal", "towers", "火眼金睛", "悟空识破伪装妖（reveal）", 2, 1.2,
     "Magical golden eyes flash to reveal a hidden demon, bright shimmering chime with a sharp sparkle "
     "and a whoosh of dispelled smoke" + FX),
    # enemies
    ("die-bone", "enemies", "白骨碎裂", "骷髅、骨鸦等白骨妖死亡", 3, 0.8,
     "Skeleton shattering into pieces, dry bones cracking and clattering onto stone" + FX),
    ("die-smoke", "enemies", "化烟", "一般妖怪死亡（狼、尸妖、小妖等）", 3, 0.9,
     "Demon dissolving into a puff of dark smoke, soft magical poof with a fading airy hiss" + FX),
    ("die-ember", "enemies", "化火星", "火焰山的火妖、火鸦死亡", 3, 0.9,
     "Fire imp bursting into embers, crackling fiery pop followed by a fizzle of sparks" + FX),
    ("die-bug", "enemies", "虫壳碎裂", "盘丝洞的蜘蛛、甲虫、飞虫死亡", 3, 0.7,
     "Giant insect shell cracking, crunchy chitin pop with a small wet squish" + FX),
    ("miss", "enemies", "闪避", "狐狸躲开攻击（miss）", 2, 0.5,
     "Quick light dodge, a fast swish of fur and cloth, nimble whoosh" + FX),
    ("wolf-howl", "enemies", "狼嚎", "一波里有狼时出场（可选）", 2, 2.5,
     "A single lone wolf howl in the distance on a cold night, eerie" + FX),
    ("crow-caw", "enemies", "鸦鸣", "一波里有骨鸦、火鸦时出场（可选）", 2, 1.0,
     "Raspy crow caw, a single eerie call" + FX),
    ("leak", "enemies", "唐僧受惊（木鱼一乱）", "妖怪走到唐僧跟前（leak）", 2, 1.2,
     "Wooden fish temple block tapped in a startled broken rhythm, a few hurried uneven knocks then sudden silence" + FX),
    ("vent", "enemies", "火坑喷火", "火焰山火坑喷发（vent）", 3, 1.6,
     "Lava vent erupting, a sudden roaring burst of fire shooting upward with crackle" + FX),
    ("vent-out", "enemies", "火坑熄灭", "芭蕉扇扑灭火坑", 2, 1.0,
     "Fire snuffed out by a gust of wind, hissing steam and a dying whoosh" + FX),
    ("pot-throw", "enemies", "投罐", "投罐妖扔出火罐（pot）", 2, 0.6,
     "Clay pot tossed through the air, short spinning whoosh" + FX),
    ("pot-smash", "enemies", "火罐碎裂", "火罐落地起火", 3, 0.9,
     "Clay pot shattering on the ground and bursting into flames, ceramic crash with a fiery whoomp" + FX),
    ("web", "enemies", "蛛网封塔", "蜘蛛精吐网封住塔（web）", 2, 1.0,
     "Sticky spider silk shooting out and wrapping around wood, stretchy tacky thwip and creak" + FX),
    # bosses
    ("boss-enter", "bosses", "妖王入场", "Boss 波开始（wave boss）", 2, 3.0,
     "Ominous boss entrance, a huge Chinese gong crash followed by deep low war drum rolls and a dark rumble, dramatic"),
    ("boss-step", "bosses", "妖王脚步", "牛魔王、白牛、百眼魔君走路", 3, 0.8,
     "Giant monster footstep, a single heavy ground-shaking stomp with a low rumble" + FX),
    ("baigu-shift", "bosses", "白骨精变身", "白骨精换形、现出原形（shift）", 2, 1.8,
     "Eerie shapeshifting transformation, ghostly whoosh with rattling bones and a cold spectral shimmer" + FX),
    ("baigu-flee", "bosses", "白骨精遁走", "白骨精被打败后化风逃走（flee）", 2, 1.4,
     "Ghostly spirit escaping as a gust of cold wind, swirling spectral whoosh fading away" + FX),
    ("summon", "bosses", "召唤骷髅", "白骨精召唤骷髅（summon）", 2, 1.5,
     "Dark summoning spell, skeletons rising from the ground, bones rattling and earth crumbling with a low eerie drone" + FX),
    ("bull-shift", "bosses", "牛魔王现原形", "牛魔王半血变白牛（shift bull）", 2, 2.5,
     "Gigantic demon bull bellowing while transforming, deep thunderous roar with rumbling earth" + FX),
    ("bull-charge", "bosses", "白牛冲撞", "白牛撞开八戒的兵", 2, 1.2,
     "Enormous bull charging, thundering hooves and a heavy body slam impact" + FX),
    ("ironfan-gust", "bosses", "铁扇公主扇风", "铁扇公主扇飞天兵（ability fan）", 2, 1.6,
     "Giant magic palm-leaf fan swung once, a huge rushing gust of hot wind" + FX),
    ("goldlight", "bosses", "金光", "百眼魔君放金光（ability goldLight）", 2, 1.8,
     "Blinding golden light bursting from a hundred eyes, bright humming magical flare with a high shimmering ring" + FX),
    ("boss-die", "bosses", "妖王伏诛", "Boss 被打倒", 2, 2.5,
     "Mighty demon king defeated, a heavy collapse with a big magical burst dissolving into smoke and a fading low gong" + FX),
    # spells
    ("ganlu", "spells", "观音甘露", "施放甘露", 2, 2.2,
     "Holy water poured from a jade vase, gentle chime bells then a soft cascading shower of water drops, serene and divine" + FX),
    ("clones", "spells", "猴毛分身", "施放分身", 2, 1.2,
     "Magic monkey hairs blown into clones, three quick puffs of magical smoke, pop pop pop, with a playful shimmer" + FX),
    ("freeze", "spells", "定身法", "施放定身法", 2, 1.3,
     "Immobilizing spell, a firm magical seal stamping down with a crystalline ringing freeze and sudden stillness" + FX),
    ("fan", "spells", "芭蕉扇", "施放芭蕉扇", 2, 1.8,
     "Magic palm-leaf fan unleashing a powerful sweeping gale, roaring wind gust that blows past" + FX),
    ("chant", "spells", "唐僧诵经", "施放诵经", 2, 3.0,
     "Buddhist sutra chanting accompaniment, steady wooden fish temple block taps with a resonant singing bowl ring, "
     "calm, no voice" + FX),
    ("spell-ready", "spells", "法术就绪", "法术冷却结束", 2, 0.7,
     "Small soft temple bell chime, a single clear ding, spell ready notification" + FX),
    # economy and waves
    ("coin", "economy", "铜钱", "打死妖怪得钱（die gold）", 3, 0.5,
     "A few ancient copper coins clinking together, small bright jingle" + FX),
    ("build", "economy", "建塔", "建塔（build）", 2, 1.4,
     "Magical clouds gathering and swirling together, soft airy whoosh building into a gentle shimmering poof" + FX),
    ("upgrade", "economy", "升级", "塔升级", 2, 1.4,
     "Power-up, rising bright chime arpeggio with a golden shimmer, Chinese bell tree" + FX),
    ("sell", "economy", "出售", "卖塔（sell）", 2, 1.0,
     "Structure dissolving into mist and a handful of coins dropping into a pouch, soft poof then jingle" + FX),
    ("wave-gong", "economy", "开波锣", "一波开始（wave）", 2, 2.0,
     "A single Chinese bronze gong struck firmly, bright crash with a long shimmering decay, battle signal"),
    ("call-early", "economy", "提前召唤战鼓", "提前召唤下一波（拿奖励金）", 2, 1.0,
     "Two quick strong war drum hits, ancient Chinese battle drum" + FX),
    # ui
    ("ui-click", "ui", "按钮", "点任何按钮", 3, 0.5,
     "Soft wooden button click, a light bamboo tap, short and clean, UI sound"),
    ("ui-open", "ui", "卷轴展开", "打开建造菜单、暂停菜单、结算框", 2, 0.7,
     "Paper scroll unrolling quickly, crisp parchment rustle, UI sound"),
    ("ui-close", "ui", "卷轴收起", "关掉菜单", 2, 0.6,
     "Paper scroll rolling up and closing, short soft parchment rustle with a light wooden tap, UI sound"),
    ("ui-deny", "ui", "金币不够", "钱不够、法术没冷却好时点了", 2, 0.5,
     "Dull muted wooden thunk, an error, not allowed, short UI sound"),
    # ending
    ("win", "ending", "胜利钟磬", "过关（end won）", 2, 5.0,
     "Victory, bright Chinese temple bells and chimes ringing together joyfully with a warm gong swell, "
     "triumphant short sting"),
    ("lose", "ending", "失败钟声", "失败（end lost）", 2, 5.0,
     "Defeat, a single deep temple bell tolling slowly, mournful and fading, solemn short sting"),
    # ambience beds, seamless loops
    ("amb-title", "ambience", "篝火噼啪", "选关页（题图里的篝火）", 2, 15.0,
     "Crackling campfire at night on a mountain cliff, gentle fire crackle and pops, soft distant wind, calm ambience",
     {"loop": True}),
    ("amb-baigu", "ambience", "白虎岭夜风", "第一难背景", 2, 20.0,
     "Desolate mountain ridge at night, cold wind through bare trees and dry grass, faint distant crows, eerie ambience",
     {"loop": True}),
    ("amb-huoyan", "ambience", "火焰山热风", "第二难背景", 2, 20.0,
     "Flaming mountain, constant low roar of distant fire and bubbling lava, hot wind and crackling embers, ambience",
     {"loop": True}),
    ("amb-pansi", "ambience", "盘丝洞滴水虫鸣", "第三难背景", 2, 20.0,
     "Dark spider cave, slow water drips echoing, soft clicking insects and a faint eerie hum, damp cave ambience",
     {"loop": True}),
]


# the one tune heard everywhere: bright and walking, sparse enough for the sound effects, ending back on its opening
# groove so the loop can close (the model has no loop switch for music)
BGM = ("bgm", "music", "背景音乐：西行路上", "全程不断：选关页、关卡、结算一直放", 3, 180.0,
       "Instrumental background music for a hand-painted ink-wash fantasy game about a small band of pilgrims walking "
       "the long road west through mountains. Traditional Chinese instruments only: a bamboo dizi flute carries a "
       "gentle, singable pentatonic melody; pipa plucks a light rhythmic pattern; guzheng arpeggios and soft glissandi "
       "fill the spaces; light hand drums and a soft frame drum keep a steady walking pulse. Moderate tempo around "
       "90 BPM, major pentatonic, bright, hopeful and adventurous, with a quiet determination. The arrangement stays "
       "medium-sparse so game sound effects can sit on top: no heavy percussion hits, no sudden loud swells, no vocals, "
       "no modern synths. Structure: main theme on dizi; a variation where pipa and dizi trade phrases; a calmer "
       "guzheng interlude with sustained flute; the main theme returns. Keep the same tempo and key the whole way and "
       "finish back on the opening groove, without a final cadence, ritardando or fade-out, so the end flows straight "
       "back into the beginning as a seamless loop.")

# second round, after the user's review (2026-12-08). The tune: "在 B 和 C 的基础上，节奏更舒缓一些". The model takes no
# audio to start from, so there are two ways in: three new takes of the same piece written slower and calmer, and B
# and C themselves slowed by 15% without changing pitch (audio.py does that with ffmpeg's atempo). The water jet and
# the coin had no take kept and no note: two more takes of the old prompt each, and two of a rewritten one. New takes
# get new letters, and for these sounds the catalogue lists only them; tools/audio_picks.json holds the user's picks.
BGM_SLOW = (
    "Instrumental background music for a hand-painted ink-wash fantasy game about a small band of pilgrims walking "
    "the long road west through mountains. Traditional Chinese instruments only: a bamboo dizi flute carries a "
    "gentle, singable pentatonic melody; pipa plucks a light rhythmic pattern; guzheng arpeggios and soft glissandi "
    "fill the spaces; a soft hand drum keeps an easy walking pulse. Slow, relaxed tempo around 72 BPM, unhurried and "
    "gently flowing, like an easy walk along a mountain path at dusk rather than a march. The flute plays long, legato, "
    "breathing phrases with space between them; pipa and guzheng play softly and let their notes ring; the drum is "
    "light and marks only the main beats. Warm, bright and hopeful, with a calm determination. The arrangement stays "
    "sparse so game sound effects can sit on top: no heavy percussion hits, no sudden loud swells, no vocals, no modern "
    "synths. Structure: main theme on dizi; a variation where pipa and dizi trade phrases; a calmer guzheng interlude "
    "with sustained flute; the main theme returns. Keep the same tempo and key the whole way and finish back on the "
    "opening groove, without a final cadence, ritardando or fade-out, so the end flows straight back into the beginning "
    "as a seamless loop.")
JET2 = ("A water dragon spits a gushing stream of water at a demon, a smooth liquid surge with a splashy rush and a soft "
        "watery whoosh, magical and natural rather than mechanical" + FX)
COIN2 = ("A single small bronze coin dropping onto a little pile of coins, warm bright metallic clink with a short "
         "pleasant ring, satisfying reward" + FX)
# third round, after the user's playtest (2026-12-08). The monkey-hair clones should be heard as a few monkeys
# appearing: the user kept the first round's puff (A) and has a small monkey's squeak laid over it three times, at three
# pitches and places, so each take here is that mix with one of four new squeaks (audio.py builds it; the squeaks are
# made only for it). Selling a tower should sound like gathering in coins, and building one like a hero jumping up
# onto the platform, heavy and full.
MONKEY = ("One small mischievous monkey popping out of thin air with a quick excited chattering squeak, a high cheeky "
          "eek-eek, cute and playful, very short" + FX)
SELL2 = ("A handful of copper coins scooped up and poured into a cloth money pouch, a bright cascading jingle of many "
         "coins settling, the satisfying sound of collecting gold" + FX)
BUILD2 = ("A heavy warrior leaps up and lands hard on a solid stone platform: a short rushing whoosh of the jump, then a "
          "deep, heavy, resonant thud of both feet slamming down, a low boom with a little rumble and dust, weighty and "
          "powerful" + FX)
# fourth round: the sale's coins poured into a pouch came out muffled; the user wants a crisp, bright coin sound and
# chose coins dropping one by one onto a pile (over reusing the kill's coin, or coins with a little bell)
SELL3 = ("A few bright gold coins dropping one after another onto a pile of gold coins: crisp, clear, high metallic "
         "clinks and tings, each with a short shimmering ring, bright and clean, no cloth pouch, nothing muffled, the "
         "satisfying sound of collecting gold" + FX)
# Wukong's hit came off after the playtest (his swing alone left the fighting too thin), so a new hit in the same round:
# a staff landing on a body, no metal ring like the first round's; two readings, a dull meaty thwack and a crisp smack
HIT_DULL = ("A hard wooden staff striking a demon's body: a solid, meaty thwack of a pole hitting flesh through cloth, "
            "punchy and short, with a dull low thump, no metal, no ring" + FX)
HIT_CRISP = ("A kung fu staff smacking an opponent's body: a sharp, snappy whack of a wooden pole hitting a padded body, "
             "crisp and punchy like a martial arts film hit, very short, no metal ring" + FX)
# made only to be mixed into other takes, never a sound of their own: (id, letters, prompt, seconds)
PARTS = [("monkey", "abcd", MONKEY, 1.0)]


def clones_mix(m):
    """The puff kept from the first round, with monkey squeak m three times over it: early and centred, then higher on
    the right, then lower on the left, each a little quieter."""
    return {"mix": [{"src": "clones_a"},
                    {"src": f"monkey_{m}", "at": 0.05, "rate": 1.0, "gain_db": -2, "pan": 0.0},
                    {"src": f"monkey_{m}", "at": 0.24, "rate": 1.13, "gain_db": -4, "pan": 0.4},
                    {"src": f"monkey_{m}", "at": 0.43, "rate": 0.9, "gain_db": -5, "pan": -0.4}]}


# sound id -> [(letter, prompt or None for the first round's, what the review page says about it, derived from)]
REDO = {
    "bgm": [("d", BGM_SLOW, "新生成 · 约 72 BPM", None), ("e", BGM_SLOW, "新生成 · 约 72 BPM", None),
            ("f", BGM_SLOW, "新生成 · 约 72 BPM", None),
            ("g", None, "B 放慢 15%", {"from": "b", "tempo": 0.85}), ("h", None, "C 放慢 15%", {"from": "c", "tempo": 0.85})],
    "dragon-jet": [("d", None, "原提示", None), ("e", None, "原提示", None), ("f", JET2, "改写提示", None), ("g", JET2, "改写提示", None)],
    "coin": [("d", None, "原提示", None), ("e", None, "原提示", None), ("f", COIN2, "改写提示", None), ("g", COIN2, "改写提示", None)],
    "clones": [(k, MONKEY, f"冒烟 A + 小猴叫声 {m.upper()}", clones_mix(m)) for k, m in zip("defg", "abcd")],
    "sell": [(k, SELL3, "金币落堆", None) for k in "ghij"],
    "build": [(k, BUILD2, "重重跳上塔台", None) for k in "defg"],
    # fifth round: the user picked E and then wanted it fuller and lower, as E itself taken down (2, 4 and 6
    # semitones: j, k, l); sixth, lower still (8, 10 and 12), shown with E and the lowest of the fifth for comparison
    "wukong-hit": [("e", HIT_DULL, "E · 现在游戏里用的", None)]
                  + [(k, None, f"E 降 {n} 个半音", {"from": "e", "rate": round(2 ** (-n / 12), 3)})
                     for k, n in (("l", 6), ("m", 8), ("n", 10), ("o", 12))],
}
# which review round each redo belongs to (the page shows the latest round on its own)
REDO_ROUND = {"clones": 3, "sell": 4, "build": 3, "wukong-hit": 6}


def redo(jobs, catalogue):
    """Add the second round's jobs and put its takes, in place of the first round's, into the catalogue."""
    for sid, takes in REDO.items():
        entry = next(c for c in catalogue if c["id"] == sid)
        first = next(j for j in jobs if j["out"].endswith(f"/{sid}_a.mp3"))
        for k, prompt, _, derived in takes:
            if derived:
                continue
            inp = dict(first["input"])
            if prompt:
                inp["prompt" if "prompt" in inp else "text"] = prompt
            jobs.append({"name": first["name"][:-1] + k, "endpoint": first["endpoint"],
                         "out": f"art-src/audio/raw/{sid}_{k}.mp3", "input": inp})
        entry.update(round=REDO_ROUND.get(sid, 2), takes=[t[0] for t in takes], labels={t[0]: t[2] for t in takes},
                     prompts={t[0]: t[1] for t in takes if t[1]}, derive={t[0]: t[3] for t in takes if t[3]})


def main():
    ids = [s[0] for s in SOUNDS]
    assert len(ids) == len(set(ids)), "duplicate sound ids"
    groups = {g for g, _ in GROUPS}
    jobs, catalogue = [], []
    for sid, group, name, trigger, takes, seconds, prompt, *extra in SOUNDS:
        assert group in groups, sid
        more = extra[0] if extra else {}
        letters = "abc"[:takes]
        for k in letters:
            jobs.append({
                "name": f"sfx-{sid}-{k}",
                "endpoint": ENDPOINT,
                "out": f"art-src/audio/raw/{sid}_{k}.mp3",
                "input": {"text": prompt, "duration_seconds": seconds, "prompt_influence": 0.5,
                          "output_format": "mp3_44100_128", **more},
            })
        catalogue.append({"id": sid, "group": group, "name": name, "trigger": trigger, "prompt": prompt,
                          "seconds": seconds, "takes": list(letters), "loop": bool(more.get("loop"))})
    sid, group, name, trigger, takes, seconds, prompt = BGM
    letters = "abc"[:takes]
    for k in letters:
        jobs.append({"name": f"music-{sid}-{k}", "endpoint": MUSIC_ENDPOINT, "out": f"art-src/audio/raw/{sid}_{k}.mp3",
                     "input": {"prompt": prompt, "music_length_ms": int(seconds * 1000), "force_instrumental": True,
                               "output_format": "mp3_44100_192"}})
    catalogue.insert(0, {"id": sid, "group": group, "name": name, "trigger": trigger, "prompt": prompt,
                         "seconds": seconds, "takes": list(letters), "loop": True})
    for sid, letters, prompt, seconds in PARTS:
        for k in letters:
            jobs.append({"name": f"sfx-{sid}-{k}", "endpoint": ENDPOINT, "out": f"art-src/audio/raw/{sid}_{k}.mp3",
                         "input": {"text": prompt, "duration_seconds": seconds, "prompt_influence": 0.5,
                                   "output_format": "mp3_44100_128"}})
    redo(jobs, catalogue)
    spec = os.path.join(ROOT, "tools", "specs", "sfx.json")
    with open(spec, "w") as f:
        json.dump(jobs, f, indent=1, ensure_ascii=False)
    cat = os.path.join(ROOT, "art-src", "audio", "sfx.json")
    os.makedirs(os.path.dirname(cat), exist_ok=True)
    with open(cat, "w") as f:
        json.dump({"groups": [{"id": g, "name": n} for g, n in GROUPS], "sounds": catalogue}, f, indent=1,
                  ensure_ascii=False)
    print(f"{len(SOUNDS)} sounds + the tune, {len(jobs)} takes -> {os.path.relpath(spec, ROOT)}, {os.path.relpath(cat, ROOT)}")


if __name__ == "__main__":
    main()
