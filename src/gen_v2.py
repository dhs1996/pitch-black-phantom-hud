# -*- coding: utf-8 -*-
"""Emit HUD v2 C# source (tabbed UI + separate opponent window)."""
import io, json, os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
P = json.load(io.open(D + r'\payload_v2.json', encoding='utf-8'))

CS = r'''using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

static class Data
{
    public static readonly Dictionary<int, string> Names = new Dictionary<int, string> __NAMES__;
    public static readonly Dictionary<int, int> NatMap = new Dictionary<int, int> __HMAP__;
    public static readonly Dictionary<int, string[]> Abil = new Dictionary<int, string[]> __ABIL__;
    public static readonly string[][] Natures = __NAT__;
    public static readonly Dictionary<int, int> Growth = new Dictionary<int, int> __GROWTH__;
    public static readonly Dictionary<int, int> DexIdx = ParseIntPairs("__DEXIDX__");
    public static byte[] CatchBits;
    public static readonly Dictionary<int, int> FinalC = ParseIntPairs("__FINALC__");
    public static readonly Dictionary<int, int[]> Learn = ParseLearn("__LEARN__");

    public class BuildInfo
    {
        public string Ability = "", Nature = "", Ev = "";
        public int[] Moves = new int[0];
    }
    public static readonly Dictionary<int, System.Collections.Generic.List<BuildInfo>> Builds =
        ParseBuilds("__BUILDS__");
    static Dictionary<int, System.Collections.Generic.List<BuildInfo>> ParseBuilds(string raw)
    {
        var d = new Dictionary<int, System.Collections.Generic.List<BuildInfo>>();
        if (raw == null) return d;
        foreach (var row in raw.Split(';'))
        {
            var f = row.Split('|');
            if (f.Length < 5) continue;
            int code;
            if (!int.TryParse(f[0], out code)) continue;
            var b = new BuildInfo();
            b.Ability = f[1]; b.Nature = f[2]; b.Ev = f[3];
            var ms = new List<int>();
            foreach (var t in f[4].Split(','))
            {
                int m;
                if (int.TryParse(t, out m)) ms.Add(m);
            }
            b.Moves = ms.ToArray();
            if (!d.ContainsKey(code)) d[code] = new System.Collections.Generic.List<BuildInfo>();
            d[code].Add(b);
        }
        return d;
    }
    public static readonly Dictionary<int, int[]> Tmm = ParseLearn("__TMM__");
    public static readonly Dictionary<int, int[]> LearnPairs = ParseLearnPairs("__LEARN__");
    public static readonly Dictionary<int, int> MovePP = ParseIntMap("__PP__");
    static Dictionary<int, int> ParseIntMap(string raw)
    {
        var d = new Dictionary<int, int>();
        if (raw == null) return d;
        foreach (var part in raw.Split(';'))
        {
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            int k, v;
            if (int.TryParse(part.Substring(0, c), out k) && int.TryParse(part.Substring(c + 1), out v)) d[k] = v;
        }
        return d;
    }

    public static int MaxPP(int moveId, int bonus)
    {
        int b;
        if (!MovePP.TryGetValue(moveId, out b)) return -1;
        return b + (b / 5) * bonus;
    }

    public static readonly Dictionary<string, string> AbilDesc = ParseStrMap("__ABILDESC__");
    static Dictionary<string, string> ParseStrMap(string raw)
    {
        var d = new Dictionary<string, string>();
        if (raw == null) return d;
        foreach (var part in raw.Split(';'))
        {
            int c = part.IndexOf('|');
            if (c <= 0) continue;
            d[part.Substring(0, c)] = part.Substring(c + 1);
        }
        return d;
    }

    public static readonly Dictionary<int, List<int[]>> Evo = ParseEvo("__EVO__");
    static Dictionary<int, List<int[]>> ParseEvo(string raw)
    {
        var d = new Dictionary<int, List<int[]>>();
        if (raw == null) return d;
        foreach (var part in raw.Split(';'))
        {
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            int code;
            if (!int.TryParse(part.Substring(0, c), out code)) continue;
            var list = new List<int[]>();
            foreach (var e in part.Substring(c + 1).Split(','))
            {
                var f = e.Split('/');
                if (f.Length < 3) continue;
                int m, prm, tgt;
                if (int.TryParse(f[0], out m) && int.TryParse(f[1], out prm) && int.TryParse(f[2], out tgt))
                    list.Add(new[] { m, prm, tgt });
            }
            d[code] = list;
        }
        return d;
    }

    public static string EvoLabel(int method, int param)
    {
        if (method == 1) return "亲密度";
        if (method == 2) return "白天亲密度";
        if (method == 3) return "夜晚亲密度";
        if (method == 4) return "Lv" + param;
        if (method == 5) return "通信交换";
        if (method == 6)
        {
            string it = ItemLabel(param);
            return it.StartsWith("#") ? "交换+道具" : "交换+" + it;
        }
        if (method == 7)
        {
            string it = ItemLabel(param);
            int cut = it.IndexOf('(');
            if (cut > 0) it = it.Substring(0, cut);
            return it.StartsWith("#") ? "使用道具" : "使用" + it;
        }
        if (method == 8) return "Lv" + param + " 攻击>防御";
        if (method == 9) return "Lv" + param + " 攻击=防御";
        if (method == 10) return "Lv" + param + " 攻击<防御";
        if (method == 11 || method == 12) return "Lv" + param + "（随机）";
        if (method == 13) return "Lv" + param;
        if (method == 14) return "Lv" + param + "（有空位）";
        if (method == 15) return "美丽度" + param;
        return "特殊条件";
    }
    static Dictionary<int, int[]> ParseLearnPairs(string raw)
    {
        var d = new Dictionary<int, int[]>();
        if (raw == null) return d;
        foreach (var part in raw.Split(';'))
        {
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            int code;
            if (!int.TryParse(part.Substring(0, c), out code)) continue;
            var list = new List<int>();
            foreach (var e in part.Substring(c + 1).Split(','))
            {
                int dash = e.IndexOf('-');
                if (dash <= 0) continue;
                int lv, mv;
                if (int.TryParse(e.Substring(0, dash), out lv) && int.TryParse(e.Substring(dash + 1), out mv))
                    list.Add((lv << 16) | (mv & 0xFFFF));
            }
            d[code] = list.ToArray();
        }
        return d;
    }

    static Dictionary<int, int[]> ParseLearn(string raw)
    {
        var d = new Dictionary<int, int[]>();
        if (raw == null) return d;
        foreach (var part in raw.Split(';'))
        {
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            int code;
            if (!int.TryParse(part.Substring(0, c), out code)) continue;
            var list = new List<int>();
            foreach (var e in part.Substring(c + 1).Split(','))
            {
                int dash = e.IndexOf('-');
                if (dash <= 0) continue;
                int lv, mv;
                if (int.TryParse(e.Substring(0, dash), out lv) && int.TryParse(e.Substring(dash + 1), out mv)) list.Add(mv);
            }
            d[code] = list.ToArray();
        }
        return d;
    }
    static Dictionary<int, int> ParseIntPairs(string s)
    {
        var d = new Dictionary<int, int>();
        if (s == null) return d;
        foreach (var part in s.Split(';'))
        {
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            int k, v;
            if (int.TryParse(part.Substring(0, c), out k) && int.TryParse(part.Substring(c + 1), out v)) d[k] = v;
        }
        return d;
    }

    // Gen3 experience thresholds (rate: 1 slow, 2 medium, 3 fast, 4 medium slow, 5 erratic, 6 fluctuating)
    public static long ExpForLevel(int rate, int n)
    {
        if (n <= 1) return 0;
        double x = n;
        switch (rate)
        {
            case 1: return (long)(5 * x * x * x / 4);
            case 2: return (long)(x * x * x);
            case 3: return (long)(4 * x * x * x / 5);
            case 4: return (long)(6 * x * x * x / 5 - 15 * x * x + 100 * x - 140);
            case 5:
                if (n <= 50) return (long)(x * x * x * (100 - x) / 50);
                if (n <= 68) return (long)(x * x * x * (150 - x) / 100);
                if (n <= 98) return (long)(x * x * x * ((1911 - 10 * x) / 3) / 500);
                return (long)(x * x * x * (160 - x) / 100);
            case 6:
                if (n < 15) return (long)(x * x * x * ((x + 1) / 3 + 24) / 50);
                if (n < 36) return (long)(x * x * x * (x + 14) / 50);
                return (long)(x * x * x * (x / 2 + 32) / 50);
            default: return (long)(x * x * x);
        }
    }

    public static int LevelFromExp(int rate, uint exp)
    {
        int lo = 1;
        for (int lv = 2; lv <= 100; lv++)
        {
            if (exp < (uint)ExpForLevel(rate, lv)) break;
            lo = lv;
        }
        return lo;
    }

    public static string[] StatusList(int st)
    {
        var l = new List<string>();
        if ((st & 0x07) != 0) l.Add("睡");
        if ((st & 0x08) != 0) l.Add("毒");
        if ((st & 0x10) != 0) l.Add("烧");
        if ((st & 0x20) != 0) l.Add("冻");
        if ((st & 0x40) != 0) l.Add("麻");
        if ((st & 0x80) != 0) l.Add("猛毒");
        return l.ToArray();
    }

    public static Color StatusColor(string s)
    {
        if (s == "毒" || s == "猛毒") return Color.FromArgb(150, 90, 190);
        if (s == "烧") return Color.FromArgb(220, 110, 40);
        if (s == "冻") return Color.FromArgb(90, 160, 210);
        if (s == "麻") return Color.FromArgb(210, 170, 40);
        return Color.FromArgb(140, 140, 150);
    }

    public static readonly string[] TypeNames = { "一般", "格斗", "飞行", "毒", "地面", "岩石", "虫", "幽灵",
        "钢", "火", "水", "草", "电", "超能", "冰", "龙", "恶" };
    public static readonly string[] StatName = { "HP", "物攻", "物防", "速度", "特攻", "特防" };
    public static readonly string[] StatShort = { "HP", "攻", "防", "速", "特攻", "特防" };

    public static readonly string EvYieldRaw = "__EVY__";
    public static readonly string FinalRaw = "__FINAL__";
    public static readonly string AbilWRaw = "__ABILW__";
    public static readonly string ItemsRaw = "__ITEM__";
    public static readonly string DropsRaw = "__DROPS__";
    public static readonly string TypesRaw = "__TYPES__";
    public static readonly string ChartRaw = "__CHART__";
    public static readonly string MovesRaw = "__MOVES__";
    public static readonly string DexRaw = "__DEX__";
    public static readonly string MapsRaw = "__MAPS__";
    public static readonly string BsRaw = "__BS__";
    public static readonly string StarsRaw = "__STARS__";

    public static readonly Dictionary<int, string> EvYield = KV(EvYieldRaw);
    public static readonly Dictionary<int, string> Items = KV(ItemsRaw);
    public static readonly Dictionary<int, string> Drops = KV(DropsRaw);
    public static readonly Dictionary<int, string> Types = KV(TypesRaw);
    public static readonly Dictionary<int, double> AbilW = KWD(AbilWRaw);
    public static readonly Dictionary<int, int[]> FinalStats = KAI(FinalRaw);
    public static readonly Dictionary<int, string[]> Moves = KMoves(MovesRaw);
    public static readonly double[][] Chart = KChart(ChartRaw);
    public static readonly string[][] Dex = KDex(DexRaw);
    public static readonly string[] Maps = MapsRaw.Split(';');
    public static readonly Dictionary<int, int[]> BaseStats = KAI(BsRaw);
    public static readonly Dictionary<int, double> Stars = KStars(StarsRaw);

    static Dictionary<int, string> KV(string raw)
    {
        var d = new Dictionary<int, string>();
        foreach (var part in raw.Split(';'))
        {
            if (part.Length == 0) continue;
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            int key;
            if (!int.TryParse(part.Substring(0, c), out key)) continue;
            d[key] = part.Substring(c + 1);
        }
        return d;
    }
    static Dictionary<int, double> KWD(string raw)
    {
        var d = new Dictionary<int, double>();
        return d;
    }
    static Dictionary<int, int[]> KAI(string raw)
    {
        var d = new Dictionary<int, int[]>();
        foreach (var part in raw.Split(';'))
        {
            if (part.Length == 0) continue;
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            int code;
            if (!int.TryParse(part.Substring(0, c), out code)) continue;
            var f = part.Substring(c + 1).Split(',');
            var v = new int[f.Length];
            for (int i = 0; i < f.Length; i++) v[i] = int.Parse(f[i]);
            d[code] = v;
        }
        return d;
    }
    static Dictionary<int, string[]> KMoves(string raw)
    {
        var d = new Dictionary<int, string[]>();
        foreach (var part in raw.Split(';'))
        {
            if (part.Length == 0) continue;
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            var f = part.Substring(c + 1).Split(',');
            if (f.Length < 4) continue;
            int kcode;
            if (!int.TryParse(part.Substring(0, c), out kcode)) continue;
            d[kcode] = new[] { f[0], f[1], f[2], f[3] };
        }
        return d;
    }
    static double[][] KChart(string raw)
    {
        var vals = raw.Split(',');
        var m = new double[17][];
        for (int a = 0; a < 17; a++)
        {
            m[a] = new double[17];
            for (int d = 0; d < 17; d++)
                m[a][d] = double.Parse(vals[a * 17 + d], System.Globalization.CultureInfo.InvariantCulture);
        }
        return m;
    }
    static string[][] KDex(string raw)
    {
        var rows = raw.Split('\n');
        var list = new List<string[]>();
        foreach (var r in rows)
        {
            if (r.Length == 0) continue;
            list.Add(r.Split('\t'));
        }
        return list.ToArray();
    }

    static Dictionary<int, double> KStars(string raw)
    {
        var d = new Dictionary<int, double>();
        foreach (var part in raw.Split(';'))
        {
            if (part.Length == 0) continue;
            int c = part.IndexOf(':');
            if (c <= 0) continue;
            int code;
            if (!int.TryParse(part.Substring(0, c), out code)) continue;
            double v;
            if (double.TryParse(part.Substring(c + 1), System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture, out v)) d[code] = v;
        }
        return d;
    }

    static Dictionary<string, int> codeByName;

    public static int AbilPoints(string name)
    {
        int p;
        return (name != null && AbilPts.TryGetValue(name, out p)) ? p : 0;
    }

    static readonly Dictionary<string, string> AbilCat = new Dictionary<string, string>
    {
        { "大力士", "进攻" }, { "瑜伽之力", "进攻" }, { "舍身", "进攻" }, { "技术高手", "进攻" },
        { "坚硬爪子", "进攻" }, { "变幻自如", "进攻" }, { "猛火", "进攻" }, { "激流", "进攻" },
        { "茂盛", "进攻" }, { "虫之预感", "进攻" },
        { "威吓", "防守" }, { "浮游", "防守" }, { "再生力", "防守" }, { "自然回复", "防守" },
        { "魔法反射", "防守" }, { "毛皮大衣", "防守" }, { "多重鳞片", "防守" }, { "坚硬", "防守" },
        { "结实", "防守" }, { "引火", "防守" }, { "蓄水", "防守" }, { "蓄电", "防守" },
        { "避雷针", "防守" }, { "神奇守护", "防守" }, { "孢子", "防守" }, { "脱皮", "防守" },
        { "精神力", "防守" }, { "静电", "防守" },
        { "加速", "速度" }, { "恶作剧之心", "速度" },
        { "同步", "防守" }, { "复制", "进攻" }, { "锐利目光", "进攻" },
        { "无防守", "进攻" }, { "逃足", "速度" }, { "蹒跚", "速度" },
        { "懒惰", "防守" }, { "慢启动", "进攻" }, { "笨拙", "防守" }, { "心情不定", "进攻" }
    };

    // 性格方向：加攻 -> 进攻；加防 -> 防守；加速 -> 速度；中性 -> 空
    static string NatureDir(Mon m)
    {
        int ni = ((m.Nature % 25) + 25) % 25;
        string up = Natures[ni][1];
        int[] f;
        string main = "";
        if (FinalStats.TryGetValue(m.Code, out f)) main = f[1] >= f[2] ? "物攻" : "特攻";
        if (up == "物攻" || up == "特攻")
            return up == main ? "进攻" : "";   // boosting the unused attack stat is wasted
        if (up == "物防" || up == "特防") return "防守";
        if (up == "速度") return "速度";
        return "";
    }

    static string CatOf(string abil)
    {
        string c;
        return AbilCat.TryGetValue(abil, out c) ? c : "";
    }

    public static bool IsBestAbility(Mon m)
    {
        return IsBestAbility(m.Code, AbilName(m.Code, m.AbilSlot), m);
    }

    // true when this ability scores strictly better than the species' other abilities
    public static bool IsBestAbility(int code, string current, Mon owner)
    {
        int nat;
        if (!NatMap.TryGetValue(code, out nat)) return false;
        string[] list;
        if (!Abil.TryGetValue(nat, out list)) return false;
        int mine = AbilPoints(current);
        int bestOther = int.MinValue;
        bool hasOther = false;
        foreach (var a in list)
        {
            if (a == null || a.Length == 0) continue;
            if (a == current) continue;
            hasOther = true;
            if (AbilPoints(a) > bestOther) bestOther = AbilPoints(a);
        }
        if (!hasOther) return false;
        if (mine > bestOther) return true;
        if (mine < bestOther) return false;

        // tie with the best alternative: fall back to the nature's direction
        string dir = owner != null ? NatureDir(owner) : "";
        if (dir.Length == 0 && owner != null)
        {
            int[] f;
            if (FinalStats.TryGetValue(code, out f) && f[1] >= 90 && f[2] >= 90) dir = "进攻";
        }
        if (dir.Length == 0) return false;
        return CatOf(current) == dir;
    }

    // ---- recommendation: ability + nature ----
    // natures listed in the guide builds (old translations normalised to the table names)
    static readonly Dictionary<int, HashSet<string>> BuildNatures = BuildNatureTable();
    static Dictionary<int, HashSet<string>> BuildNatureTable()
    {
        var d = new Dictionary<int, HashSet<string>>();
        foreach (var kv in Builds)
        {
            foreach (var b in kv.Value)
            {
                string n = NormNature(b.Nature);
                if (n.Length == 0) continue;
                HashSet<string> set;
                if (!d.TryGetValue(kv.Key, out set)) { set = new HashSet<string>(); d[kv.Key] = set; }
                set.Add(n);
            }
        }
        return d;
    }
    static string NormNature(string n)
    {
        if (n == null) return "";
        if (n == "保守") return "内敛";
        if (n == "开朗") return "爽朗";
        if (n == "沉着") return "温和";
        if (n == "大胆") return "大胆";
        return n;
    }
    // abilities listed in the guide builds (old translations normalised to the hack names)
    static readonly Dictionary<int, HashSet<string>> BuildAbils = BuildAbilTable();
    static Dictionary<int, HashSet<string>> BuildAbilTable()
    {
        var d = new Dictionary<int, HashSet<string>>();
        foreach (var kv in Builds)
        {
            foreach (var b in kv.Value)
            {
                if (b.Ability == null) continue;
                foreach (var raw in b.Ability.Split('/'))
                {
                    string n = NormAbility1(raw.Trim());
                    if (n.Length == 0) continue;
                    HashSet<string> set;
                    if (!d.TryGetValue(kv.Key, out set)) { set = new HashSet<string>(); d[kv.Key] = set; }
                    set.Add(n);
                }
            }
        }
        return d;
    }
    static string NormAbility1(string n)
    {
        if (n == "浮游") return "飘浮";
        if (n == "净体") return "恒净之躯";
        if (n == "起沙") return "扬沙";
        if (n == "鲨鱼皮") return "粗糙皮肤";
        if (n == "根性") return "毅力";
        return n;
    }
    public static bool IsRecommendedAbility(Mon m)
    {
        if (IsBestAbility(m)) return true;
        HashSet<string> set;
        return BuildAbils.TryGetValue(m.Code, out set) && set.Contains(AbilName(m.Code, m.AbilSlot));
    }

    // physical or special attacker of the final form
    public static string MainDir(int code)
    {
        string rd = RecommendDir(code);
        if (rd.IndexOf("物攻") >= 0 && rd.IndexOf("特攻") < 0) return "物攻";
        if (rd.IndexOf("特攻") >= 0 && rd.IndexOf("物攻") < 0) return "特攻";
        int fc;
        if (!FinalC.TryGetValue(code, out fc) || fc <= 0) fc = code;
        int[] fin;
        if (FinalStats.TryGetValue(fc, out fin) && fin.Length >= 7) return fin[1] >= fin[2] ? "物攻" : "特攻";
        return "物攻";
    }
    public static string DefaultNature(int code)
    {
        return MainDir(code) == "特攻" ? "内敛" : "固执";
    }
    public static bool IsRecommendedNature(Mon m)
    {
        int ni = ((m.Nature % 25) + 25) % 25;
        string nm = Natures[ni][0];
        if (nm == DefaultNature(m.Code)) return true;
        HashSet<string> set;
        return BuildNatures.TryGetValue(m.Code, out set) && set.Contains(nm);
    }
    public static bool IsRecommended(Mon m)
    {
        return IsRecommendedAbility(m) && IsRecommendedNature(m);
    }

    public static int CodeOf(string name)
    {
        if (codeByName == null)
        {
            codeByName = new Dictionary<string, int>();
            foreach (var kv in Names)
                if (!codeByName.ContainsKey(kv.Value)) codeByName[kv.Value] = kv.Key;
        }
        int c;
        return codeByName.TryGetValue(name, out c) ? c : -1;
    }

    static readonly HashSet<string> SetupMoves = new HashSet<string> { "剑舞", "龙之舞", "冥想", "蝶舞", "生长", "巨大化", "岩石打磨", "破壳", "鼓腹", "磨爪" };
    static readonly HashSet<string> PrioMoves = new HashSet<string> { "电光石火", "子弹拳", "音速拳", "影子偷袭", "水手里剑", "冰砾", "突袭", "神速", "下马威" };
    static readonly HashSet<string> RecMoves = new HashSet<string> { "自我再生", "寄生种子", "月光", "晨光", "光合作用", "睡觉", "羽栖" };

    // recommended training direction, derived from the final form's stats and movepool
    public static string RecommendDir(int code)
    {
        int fc;
        if (!FinalC.TryGetValue(code, out fc) || fc <= 0) fc = code;
        int[] fin;
        if (!FinalStats.TryGetValue(fc, out fin) || fin.Length < 7) return "";
        // FINAL layout: BST, spa, atk, spe, def, spd, hp
        int hp = fin[6], atk = fin[1], def = fin[4], spe = fin[3], spa = fin[2];
        var all = new List<int>();
        int[] ls;
        if (Learn.TryGetValue(fc, out ls)) all.AddRange(ls);
        int[] tmv;
        if (Tmm.TryGetValue(fc, out tmv)) all.AddRange(tmv);
        string mine = TypeOf(fc);
        var mineSet = new HashSet<string>(mine.Split('/'));
        int phys = 0, spec = 0;
        var seen = new HashSet<int>();
        foreach (var mid in all)
        {
            if (!seen.Add(mid)) continue;
            string[] mv;
            if (!Moves.TryGetValue(mid, out mv)) continue;
            int pw;
            if (!int.TryParse(mv[1], out pw) || pw < 60) continue;
            if (!mineSet.Contains(mv[2])) continue;
            if (mv[3] == "物") phys++;
            else if (mv[3] == "特") spec++;
        }
        string main;
        if (phys == 0 && spec == 0) main = atk >= spa ? "物攻" : "特攻";
        else if (phys >= spec * 1.6) main = "物攻";
        else if (spec >= phys * 1.6) main = "特攻";
        else main = "双刀";
        if (spe >= 85) return "速度+" + main;
        return main + "+HP";
    }

    // how much the final form's movepool adds on top of the stat-based score
    public static double BuildBonus(int code)
    {
        int fc;
        if (!FinalC.TryGetValue(code, out fc) || fc <= 0) fc = code;
        var all = new List<int>();
        int[] ls;
        if (Learn.TryGetValue(fc, out ls)) all.AddRange(ls);
        else if (Learn.TryGetValue(code, out ls)) all.AddRange(ls);
        int[] tmv;
        if (Tmm.TryGetValue(fc, out tmv)) all.AddRange(tmv);
        else if (Tmm.TryGetValue(code, out tmv)) all.AddRange(tmv);
        if (all.Count == 0) return 0;
        string mine = TypeOf(fc);
        if (mine == "?") mine = TypeOf(code);
        var mineSet = new HashSet<string>(mine.Split('/'));
        int best = 0;
        var cover = new HashSet<string>();
        bool setup = false, prio = false, rec = false;
        foreach (var mid in all)
        {
            string[] mv;
            if (!Moves.TryGetValue(mid, out mv)) continue;
            string nm = mv[0];
            if (SetupMoves.Contains(nm)) setup = true;
            if (PrioMoves.Contains(nm)) prio = true;
            if (RecMoves.Contains(nm)) rec = true;
            int pw;
            if (!int.TryParse(mv[1], out pw) || pw < 60) continue;
            if (mv[3] != "物" && mv[3] != "特") continue;
            if (mineSet.Contains(mv[2])) { if (pw > best) best = pw; }
            else cover.Add(mv[2]);
        }
        double b = 0;
        if (best >= 110) b += 0.4;
        else if (best >= 80) b += 0.25;
        else if (best >= 60) b += 0.1;
        else b -= 0.5;
        if (cover.Count >= 3) b += 0.2;
        else if (cover.Count >= 2) b += 0.1;
        if (setup) b += 0.15;
        if (prio) b += 0.1;
        if (rec) b += 0.05;
        return b;
    }

    // same formula the party/enemy panels use (slot-0 ability)
    public static double DexStarValue(int code, string fallback)
    {
        if (code >= 0)
        {
            int sc = Score(code, AbilName(code, 0));
            if (sc > 0) return Math.Max(0.5, Math.Min(5.0, sc / 20.0 + BuildBonus(code)));
        }
        double fb;
        if (double.TryParse(fallback, System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture, out fb)) return fb;
        return 0.5;
    }

    // fixed-damage moves: % of the target's max HP (-1 = not fixed)
    public static double FixedDmgPct(int mid, int level, int targetMaxHp, int targetHp)
    {
        int mx = targetMaxHp < 1 ? 1 : targetMaxHp;
        if (mid == 82) return 40.0 * 100.0 / mx;                 // 龙之怒: 40
        if (mid == 69) return level * 100.0 / mx;                // 地球上投: user level
        if (mid == 162) return (targetHp / 2.0) * 100.0 / mx;    // 愤怒门牙: half of current HP
        return -1;
    }
    // one-hit KO moves
    public static readonly HashSet<int> OhkoMoves = new HashSet<int> { 12, 32, 90 };

    public static string MonName(int code)
    {
        string v;
        return Names.TryGetValue(code, out v) ? v : ("0x" + code.ToString("X3"));
    }
    public static string TypeOf(int code)
    {
        string v;
        return Types.TryGetValue(code, out v) ? v : "?";
    }
    public static string AbilName(int code, int slot)
    {
        int nat;
        if (!NatMap.TryGetValue(code, out nat)) return "—";
        string[] a;
        if (!Abil.TryGetValue(nat, out a)) return "—";
        string v = (slot == 1 && a[1] != "") ? a[1] : a[0];
        return v == "" ? "—" : v;
    }
    public static double Eff(string atk, string defList)
    {
        int ai = Array.IndexOf(TypeNames, atk);
        if (ai < 0) return 1;
        double v = 1;
        foreach (var dn in defList.Split('/'))
        {
            int di = Array.IndexOf(TypeNames, dn);
            if (di >= 0) v *= Chart[ai][di];
        }
        return v;
    }
    public static string EvYieldOf(int code)
    {
        string v;
        return EvYield.TryGetValue(code, out v) ? v : "—";
    }
    public static string ItemLabel(int id)
    {
        if (id <= 0) return "无";
        string nm;
        return Items.TryGetValue(id, out nm) ? nm + "(#" + id + ")" : "#" + id;
    }
    public static string DropLabel(int code)
    {
        string raw;
        if (!Drops.TryGetValue(code, out raw) || raw.Length == 0) return "";
        var parts = new List<string>();
        foreach (var it in raw.Split(';'))
        {
            var seg = it.Split(':');
            if (seg.Length < 2) continue;
            string nm = seg[0], idTxt = "", pct;
            if (seg.Length >= 3)
            {
                if (seg[1].StartsWith("#")) idTxt = "(" + seg[1] + ")";
                pct = seg[2];
            }
            else pct = seg[1];
            parts.Add(nm + idTxt + "(" + pct + "%)");
        }
        return string.Join("、", parts.ToArray());
    }
    public static bool ShowAi;   // 设置页「智能抓捕分析」开关，默认关
    public static bool ShowDouble;             // show the second opponent (double battles)
    public static bool ShowEnemyItem = true;   // 设置页「显示对手携带物品」开关

    public static readonly Dictionary<string, int> AbilPts = new Dictionary<string, int>
    {
        { "威吓", 10 }, { "飘浮", 10 }, { "大力士", 10 }, { "加速", 10 }, { "神奇守护", 10 }, { "多重鳞片", 10 },
        { "恶作剧之心", 10 }, { "变幻自如", 10 }, { "技术高手", 9 }, { "舍身", 9 }, { "再生力", 9 }, { "魔法镜", 9 },
        { "魔法防守", 9 }, { "自信过度", 9 }, { "踩影", 9 }, { "纯朴", 9 }, { "胆怯", 8 }, { "下载", 8 }, { "坚硬岩石", 8 }, { "适应力", 8 },
        { "铁拳", 8 }, { "过滤", 8 }, { "储水", 7 }, { "蓄电", 7 }, { "引火", 7 }, { "避雷针", 7 }, { "日照", 7 },
        { "降雨", 7 }, { "扬沙", 7 }, { "降雪", 7 }, { "干燥皮肤", 7 }, { "叶绿素", 7 }, { "悠游自如", 7 }, { "拨沙", 7 },
        { "自然回复", 7 }, { "正义之心", 7 }, { "食草", 7 }, { "神奇鳞片", 7 }, { "毅力", 6 }, { "活力", 6 }, { "复眼", 6 },
        { "天恩", 6 }, { "同步", 6 }, { "复制", 6 }, { "结实", 6 }, { "坚硬脑袋", 6 }, { "精神力", 5 }, { "孢子", 5 },
        { "静电", 4 }, { "锐利目光", 4 }, { "蜕皮", 4 }, { "沙隐", 3 }, { "雪隐", 3 }, { "不屈之心", 3 }, { "虫之预感", 3 },
        { "猛火", 3 }, { "激流", 3 }, { "茂盛", 3 }, { "飞毛腿", 3 }, { "柔软", 3 }, { "我行我素", 3 }, { "迟钝", 3 },
        { "干劲", 3 }, { "单纯", 3 }, { "沙穴", 3 }, { "沙之力", 3 }, { "冰冻之躯", 3 }, { "湿润之躯", 3 }, { "火焰之躯", 3 },
        { "雨盘", 3 }, { "梦魇", 3 }, { "奇迹皮肤", 3 }, { "防尘", 3 }, { "变色", 3 }, { "磁力", 3 }, { "战斗盔甲", 3 },
        { "硬壳盔甲", 3 }, { "白色烟雾", 3 }, { "气闸", 3 }, { "无关天气", 3 }, { "黏着", 2 }, { "毒刺", 2 }, { "污泥浆", 2 },
        { "早起", 2 }, { "不眠", 2 }, { "斗争心", 2 }, { "怪力钳", 2 }, { "捡拾", 2 }, { "正电", 2 }, { "负电", 2 },
        { "察觉", 2 }, { "危险预知", 2 }, { "预知梦", 2 }, { "心灵感应", 2 }, { "紧张感", 2 }, { "轻金属", 2 }, { "重金属", 2 },
        { "诅咒之躯", 4 }, { "铁刺", 4 }, { "顺手牵羊", 4 }, { "收获", 4 }, { "迷人之躯", 4 }, { "狙击手", 4 }, { "超幸运", 4 },
        { "有色眼镜", 5 }, { "分析", 5 }, { "连续攻击", 5 }, { "胜利之星", 4 }, { "压迫感", 5 }, { "电气引擎", 5 }, { "引水", 5 },
        { "厚脂肪", 5 }, { "免疫", 5 }, { "毒疗", 5 }, { "治愈之心", 4 }, { "友好防守", 3 }, { "鳞粉", 3 }, { "隔音", 4 },
        { "水幕", 4 }, { "湿气", 3 }, { "逃跑", -6 }, { "蹒跚", -6 }, { "懒惰", -12 }, { "慢启动", -12 }, { "笨拙", -8 },
        { "无防守", -8 }, { "阴晴不定", -10 }, { "懦弱", -10 }, { "心情不定", -10 }, { "涡轮火焰", 6 }, { "兆级电压", 6 },
        { "变身者", 6 }, { "幻觉", 6 }, { "唱反调", 7 }, { "不服输", 6 }, { "破格", 6 }, { "强行", 6 }, { "恶臭", -2 },
        { "轻装", 7 }, { "中毒激升", 4 }, { "太阳之力", 4 }, { "引爆", 3 }, { "恒净之躯", 4 },
        { "胆量", 5 }, { "粗糙皮肤", 4 }, { "贪吃鬼", 3 }, { "叶子防守", 2 }, { "吸盘", 2 }, { "愤怒穴位", 2 }
    };

    public static int Score(int code, string ability)
    {
        int[] f;
        if (!FinalStats.TryGetValue(code, out f)) return 0;
        int bst = f[0], atk = f[1], spa = f[2], spe = f[3];
        double bstPct = Clamp01((bst - 300.0) / 380.0);
        double off = Math.Max(atk, spa) + 0.6 * spe;
        double dist = Clamp01((off - 80.0) / 120.0);
        double v = 50.0 * bstPct + 40.0 * dist;
        int pts = 0;
        if (ability != null) AbilPts.TryGetValue(ability, out pts);
        int sc = (int)Math.Round(v) + pts;
        return sc < 0 ? 0 : (sc > 100 ? 100 : sc);
    }
    static double Clamp01(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }

    // species score plus the individual's nature fit
    public static int ScoreMon(Mon m)
    {
        int sc = Score(m.Code, AbilName(m.Code, m.AbilSlot));
        int[] f;
        int ni = ((m.Nature % 25) + 25) % 25;
        if (FinalStats.TryGetValue(m.Code, out f))
        {
            string main = f[1] >= f[2] ? "物攻" : "特攻";
            string other = main == "物攻" ? "特攻" : "物攻";
            string up = Natures[ni][1], dn = Natures[ni][2];
            if (up == main) sc += 6;
            else if (up == "速度") sc += 3;
            else if (up == "物防" || up == "特防") sc += 1;
            else if (up == other) sc -= 4;          // wasted bonus
            if (dn == main) sc -= 6;
            else if (dn == "速度") sc -= 4;
            else if (dn == "物防" || dn == "特防") sc -= 2;
            else if (dn == other) sc += 1;          // harmless drop
        }
        return sc < 0 ? 0 : (sc > 100 ? 100 : sc);
    }
    public static string ScoreLabel(int sc)
    {
        if (sc >= 85) return "顶级";
        if (sc >= 70) return "优秀";
        if (sc >= 55) return "值得培养";
        if (sc >= 40) return "一般";
        return "不推荐";
    }
}

class Mon
{
    public int Code, Level, Hp, MaxHp, Nature, AbilSlot, Item;
    public int Atk, Def, Spe, Spa, Spd;
    public int[] Ev = new int[6], Iv = new int[6];
    public int[] Moves4 = new int[4];
    public int[] Pp4 = new int[4];
    public int PpBonus;
    public int Slot;
    public uint Pid;
    public uint Exp;
    public byte Status;
    public bool Shiny;
}

static class Bridge
{
    [StructLayout(LayoutKind.Sequential)]
    struct MEMORY_BASIC_INFORMATION
    {
        public IntPtr BaseAddress, AllocationBase;
        public uint AllocationProtect;
        public IntPtr RegionSize;
        public uint State, Protect, Type;
    }
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(int acc, bool inh, int pid);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, IntPtr size, out IntPtr read);
    [DllImport("kernel32.dll")] static extern IntPtr VirtualQueryEx(IntPtr h, IntPtr addr, out MEMORY_BASIC_INFORMATION mbi, IntPtr len);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);

    const int PROCESS_QUERY_INFORMATION = 0x400, PROCESS_VM_READ = 0x10;
    const uint MEM_COMMIT = 0x1000, PAGE_NOACCESS = 0x01, PAGE_GUARD = 0x100;

    public static IntPtr Proc = IntPtr.Zero;
    public static int Pid;
    public static long PartyBase = -1;
    public static long EnemyAddr = -1;
    public static List<Mon> Party = new List<Mon>();
    public static Mon Enemy;
    public static Mon Enemy2;
    public static List<Mon> EnemyParty = new List<Mon>();
    public static int EnemySelect;
    public const int BoxOffset = 0x29814;   // historic offset, kept for reference
    public static long BoxBase = -1;        // located at runtime
    public static bool BoxesFresh;          // last RefreshBoxes actually read memory
    public static string SavPath = "";
    public static string BoxSource = "";    // "live" or "save"
    static DateTime saveStamp = DateTime.MinValue;
    public static readonly System.Collections.Generic.List<Mon>[] BoxMons =
        new System.Collections.Generic.List<Mon>[14];
    public static long BattleBase = -1;   // gBattleMons; battler records 0x100 apart
    public static int EnemyActive;        // opponents actually on the field (1 or 2)
    public static int EnemySlot = -1;     // opposing party index currently on the field
    public static bool EnemySelectManual;  // player clicked a row to inspect
    static int lastOnField = -1;
    public static int EnemySlotB = -1;    // second opposing slot (doubles)
    public static int PlayerSlotA = -1;   // party index of battler 0 (-1 = unknown)
    public static int PlayerSlotB = -1;   // party index of battler 1 (doubles)
    public static string Status = "";

    // memory offsets, configurable per ROM version (see the settings page)
    public static int OffParty = 0x244EC;   // gPlayerParty relative to the EWRAM allocation base
    public static int OffEnemy = 0x258;     // gEnemyParty relative to the party
    public static int OffLevel = 0x54;      // level byte inside a 100-byte record
    public static int OffPos = 0x12E74;     // gObjectEvents[0] coords relative to the party
    public static bool FightActive;
    public static string ProcName = "mGBA";

    static readonly int[][] Order = {
        new[]{0,1,2,3},new[]{0,1,3,2},new[]{0,2,1,3},new[]{0,2,3,1},new[]{0,3,1,2},new[]{0,3,2,1},
        new[]{1,0,2,3},new[]{1,0,3,2},new[]{1,2,0,3},new[]{1,2,3,0},new[]{1,3,0,2},new[]{1,3,2,0},
        new[]{2,0,1,3},new[]{2,0,3,1},new[]{2,1,0,3},new[]{2,1,3,0},new[]{2,3,0,1},new[]{2,3,1,0},
        new[]{3,0,1,2},new[]{3,0,2,1},new[]{3,1,0,2},new[]{3,1,2,0},new[]{3,2,0,1},new[]{3,2,1,0}
    };

    public static uint U32(byte[] b, int o) { return (uint)(b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)); }
    static int U16(byte[] b, int o) { return b[o] | (b[o + 1] << 8); }

    public static bool ReadBytes(long addr, byte[] buf, int len)
    {
        IntPtr got;
        return ReadProcessMemory(Proc, (IntPtr)addr, buf, (IntPtr)len, out got) && got.ToInt64() == len;
    }

    public static bool ParseMon(byte[] b, int o, out Mon m)
    {
        m = null;
        if (o + 100 > b.Length) return false;
        uint pid = U32(b, o), otid = U32(b, o + 4);
        if (pid == 0 && otid == 0) return false;
        if ((b[o + 0x13] & 0x02) == 0) return false;
        int lvl = b[o + OffLevel];
        if (lvl < 1 || lvl > 100) return false;
        uint key = pid ^ otid;
        var dec = new byte[48];
        for (int i = 0; i < 12; i++)
        {
            uint w = U32(b, o + 0x20 + i * 4) ^ key;
            dec[i * 4] = (byte)w; dec[i * 4 + 1] = (byte)(w >> 8);
            dec[i * 4 + 2] = (byte)(w >> 16); dec[i * 4 + 3] = (byte)(w >> 24);
        }
        ushort sum = 0;
        for (int i = 0; i < 24; i++) sum += (ushort)U16(dec, i * 2);
        if (sum != U16(b, o + 0x1C)) return false;
        var ord = Order[pid % 24];
        int gp = Array.IndexOf(ord, 0) * 12, ap = Array.IndexOf(ord, 1) * 12,
            ep = Array.IndexOf(ord, 2) * 12, mp = Array.IndexOf(ord, 3) * 12;
        int code = U16(dec, gp);
        if (code < 1 || code > 0x19B) return false;
        var mm = new Mon();
        mm.Pid = pid; mm.Code = code; mm.Level = lvl; mm.Nature = (int)(pid % 25);
        // Gen3 shiny: (pidHi ^ pidLo ^ tid ^ sid) < 8
        mm.Shiny = ((((pid >> 16) ^ (pid & 0xFFFF) ^ (otid & 0xFFFF) ^ (otid >> 16)) & 0xFFFF) < 8);
        mm.AbilSlot = (U16(dec, mp + 6) >> 15) & 1;
        mm.Hp = U16(b, o + 0x56); mm.MaxHp = U16(b, o + 0x58);
        mm.Atk = U16(b, o + 0x5A); mm.Def = U16(b, o + 0x5C);
        mm.Spe = U16(b, o + 0x5E); mm.Spa = U16(b, o + 0x60); mm.Spd = U16(b, o + 0x62);
        mm.Item = U16(dec, gp + 2);
        mm.Exp = U32(dec, gp + 4);
        mm.PpBonus = dec[gp + 8];
        mm.PpBonus = dec[gp + 8];
        mm.Status = b[o + 0x50];
        for (int i = 0; i < 4; i++) mm.Moves4[i] = U16(dec, ap + i * 2);
        for (int i = 0; i < 4; i++) mm.Pp4[i] = dec[ap + 8 + i];
        for (int i = 0; i < 6; i++) mm.Ev[i] = dec[ep + i];
        int ivw = U16(dec, mp + 4) | (U16(dec, mp + 6) << 16);
        for (int i = 0; i < 6; i++) mm.Iv[i] = (ivw >> (i * 5)) & 31;
        m = mm;
        return true;
    }

    public static bool dumpMode;
    public static string DumpRanges()
    {
        var sb = new System.Text.StringBuilder();
        sb.AppendLine("saveRanges=" + saveRanges.Count);
        foreach (var r in saveRanges) sb.AppendLine(string.Format("  range 0x{0:X}..0x{1:X}", r[0], r[1]));
        sb.AppendLine("savBytes=" + (savBytes == null ? 0 : savBytes.Length));
        return sb.ToString();
    }
    public static readonly System.Text.StringBuilder DumpLog = new System.Text.StringBuilder();

    static void DumpCand(long addr, int score, int code, int level, int hp, int maxhp)
    {
        DumpLog.AppendLine(string.Format("cand 0x{0:X} score={1} code={2} lv={3} hp={4}/{5}",
            addr, score, code, level, hp, maxhp));
    }

    static HashSet<uint> savePids;
    static byte[] savBytes;
    static readonly List<long[]> saveRanges = new List<long[]>();

    static void LoadSavePids()
    {
        savePids = new HashSet<uint>();
        try
        {
            string dir = AppDomain.CurrentDomain.BaseDirectory;
            var files = System.IO.Directory.GetFiles(dir, "*.sav");
            if (files.Length == 0) return;
            byte[] data = null;
            foreach (var f in files)
            {
                try
                {
                    using (var fs = new System.IO.FileStream(f, System.IO.FileMode.Open,
                        System.IO.FileAccess.Read, System.IO.FileShare.ReadWrite))
                    {
                        var buf = new byte[fs.Length];
                        fs.Read(buf, 0, buf.Length);
                        if (data == null || buf.Length > data.Length) data = buf;
                    }
                }
                catch { }
            }
            if (data == null) return;
            savBytes = data;
            for (int i = 0; i + 100 <= data.Length; i += 4)
            {
                Mon m;
                if (!ParseMon(data, i, out m)) continue;
                savePids.Add(m.Pid);
                if (savePids.Count > 40) break;
            }
        }
        catch { }
    }

    static long AllocationBaseOf(long addr)
    {
        var mbi = new MEMORY_BASIC_INFORMATION();
        if (VirtualQueryEx(Proc, (IntPtr)addr, out mbi, (IntPtr)Marshal.SizeOf(mbi)) == IntPtr.Zero) return -1;
        return mbi.AllocationBase.ToInt64();
    }

    static bool InSaveRange(long addr)
    {
        foreach (var r in saveRanges)
            if (addr >= r[0] && addr < r[1]) return true;
        return false;
    }

    // a real save copy must also match a second, far-away window of the file
    static bool VerifySaveBase(long start)
    {
        if (savBytes == null || savBytes.Length < 0x9000) return false;
        var probe = new byte[64];
        if (!ReadBytes(start + 0x8000, probe, 64)) return false;
        for (int k = 0; k < 64; k++) if (probe[k] != savBytes[0x8000 + k]) return false;
        return true;
    }

    static void MarkSaveBuffer(byte[] chunk, int n, long chunkAddr)
    {
        if (savBytes == null || savBytes.Length < 0x4000) return;
        if (saveRanges.Count > 8) return;
        int sigOff = -1;
        for (int o = 0; o + 32 <= savBytes.Length; o += 4)
        {
            int nz = 0;
            for (int k = 0; k < 32; k++) if (savBytes[o + k] != 0) nz++;
            if (nz >= 20) { sigOff = o; break; }
        }
        if (sigOff < 0) return;
        if (sigOff + 24 > savBytes.Length) return;
        for (int i = 0; i + 24 <= n; i++)
        {
            if (chunk[i] != savBytes[sigOff]) continue;
            bool ok = true;
            for (int k = 1; k < 24; k++)
                if (chunk[i + k] != savBytes[sigOff + k]) { ok = false; break; }
            if (!ok) continue;
            long start = chunkAddr + i - sigOff;
            if (!VerifySaveBase(start)) continue;
            saveRanges.Add(new[] { start, start + savBytes.Length + 0x100 });
        }
    }

    static bool FindParty()
    {
        var buf = new byte[1 << 20];
        var mbi = new MEMORY_BASIC_INFORMATION();
        long addr = 0;
        IntPtr got;
        saveRanges.Clear();
        long best = -1; int bestScore = int.MinValue;
        while (VirtualQueryEx(Proc, (IntPtr)addr, out mbi, (IntPtr)Marshal.SizeOf(mbi)) != IntPtr.Zero)
        {
            long baseAddr = mbi.BaseAddress.ToInt64();
            long size = mbi.RegionSize.ToInt64();
            if (size <= 0) break;
            bool ok = mbi.State == MEM_COMMIT && (mbi.Protect & PAGE_NOACCESS) == 0 && (mbi.Protect & PAGE_GUARD) == 0;
            if (ok && size < 256L * 1024 * 1024)
            {
                const int CHUNK = 0x10000;
                for (long off = 0; off + 100 < size; off += CHUNK)
                {
                    int chunk = (int)Math.Min((long)CHUNK + 128, size - off);
                    if (!ReadProcessMemory(Proc, (IntPtr)(baseAddr + off), buf, (IntPtr)chunk, out got)) continue;
                    int n = got.ToInt32();
                    if (n < 100) continue;
                    MarkSaveBuffer(buf, n, baseAddr + off);
                    for (int i = 0; i + 100 <= n; i += 4)
                    {
                        if (buf[i + OffLevel] < 1 || buf[i + OffLevel] > 100) continue;
                        Mon t;
                        if (!ParseMon(buf, i, out t)) continue;
                        long cand = baseAddr + off + i;
                        int slots = 1;
                        for (int s2 = 1; s2 < 6; s2++)
                        {
                            if (i + s2 * 100 + 100 > n) break;
                            Mon t2;
                            if (!ParseMon(buf, i + s2 * 100, out t2)) break;
                            slots++;
                        }
                        int sc = slots * 100;
                        var probe = new byte[100];
                        if (ReadBytes(cand + 0x258, probe, 100)) { Mon t3; if (ParseMon(probe, 0, out t3)) sc += 200; }
                        long d = cand - AllocationBaseOf(cand);
                        if (d == OffParty) sc += 5000;    // the configured layout wins when present
                        if (dumpMode && DumpLog.Length < 20000)
                            DumpLog.AppendLine(string.Format("hit cand=0x{0:X} delta=0x{1:X} slots={2} code={3} lvl={4} sc={5}",
                                cand, d, slots, t.Code, t.Level, sc));
                        if (sc > bestScore) { bestScore = sc; best = cand; }
                    }
                }
            }
            addr = baseAddr + size;
            if (addr > 0x7FFFFFFFFFFF) break;
        }
        if (best < 0) best = FindEmptyPartyBase();
        if (best < 0) return false;
        PartyBase = best;
        return true;
    }

    // brand-new save before the starter: the party block is all zero, so there is no mon to anchor on.
    // Locate the EWRAM allocation (0x48000) whose party block is empty and whose player coords are sane.
    static long FindEmptyPartyBase()
    {
        var mbi = new MEMORY_BASIC_INFORMATION();
        long addr = 0;
        long found = -1;
        while (VirtualQueryEx(Proc, (IntPtr)addr, out mbi, (IntPtr)Marshal.SizeOf(mbi)) != IntPtr.Zero)
        {
            long baseAddr = mbi.BaseAddress.ToInt64();
            long size = mbi.RegionSize.ToInt64();
            if (size <= 0) break;
            bool ok = mbi.State == MEM_COMMIT && (mbi.Protect & PAGE_NOACCESS) == 0 && (mbi.Protect & PAGE_GUARD) == 0;
            if (ok && baseAddr == mbi.AllocationBase.ToInt64() && size >= 0x40000 && size <= 0x80000)
            {
                var probe = new byte[600];
                if (ReadBytes(baseAddr + OffParty, probe, probe.Length))
                {
                    bool empty = true;
                    for (int i = 0; i < probe.Length; i++) if (probe[i] != 0) { empty = false; break; }
                    if (empty)
                    {
                        var co = new byte[4];
                        if (ReadBytes(baseAddr + OffParty + OffPos, co, 4))
                        {
                            int x = co[0] | (co[1] << 8), y = co[2] | (co[3] << 8);
                            if (x <= 0x400 && y <= 0x400 && (x | y) != 0) found = baseAddr + OffParty;
                        }
                    }
                }
            }
            addr = baseAddr + size;
            if (addr > 0x7FFFFFFFFFFF) break;
        }
        return found;
    }

    static bool ProcessAlive()
    {
        try
        {
            var p = System.Diagnostics.Process.GetProcessById(Pid);
            return !p.HasExited;
        }
        catch { return false; }
    }

    static bool EnsureProcess()
    {
        if (Proc != IntPtr.Zero)
        {
            if (ProcessAlive()) return true;
            // emulator was closed: drop the stale handle so we re-attach on the next launch
            try { CloseHandle(Proc); } catch { }
            Proc = IntPtr.Zero; Pid = 0; PartyBase = -1; Enemy = null; EnemyRaw = null;
        }
        int newPid = FindPid();
        if (newPid == 0)
        {
            Status = "未找到模拟器进程（" + ProcName + "）";
            Party = new List<Mon>(); Enemy = null; EnemyRaw = null;
            return false;
        }
        if (newPid != Pid) { Party = new List<Mon>(); Enemy = null; EnemyRaw = null; }
        Pid = newPid;
        Proc = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, false, Pid);
        if (Proc == IntPtr.Zero) { Status = "打不开模拟器进程"; return false; }
        PartyBase = -1;
        Enemy = null; EnemyRaw = null;
        LoadSavePids();
        return true;
    }

    static int failCount;

    static void HardReset()
    {
        try { if (Proc != IntPtr.Zero) CloseHandle(Proc); } catch { }
        Proc = IntPtr.Zero; Pid = 0; PartyBase = -1;
        Party = new List<Mon>(); Enemy = null; EnemyRaw = null;
        failCount = 0;
    }

    public static bool RefreshData()
    {
        if (!EnsureProcess()) { Party = new List<Mon>(); Enemy = null; EnemyRaw = null; Status = "等待模拟器"; return false; }
        if (PartyBase < 0 && !FindParty())
        {
            Status = "没找到队伍数据";
            if (++failCount >= 6) HardReset();
            return false;
        }
        try
        {
            var cbit = new byte[52];
            if (ReadBytes(PartyBase - OffParty + 0x2434D, cbit, cbit.Length)) Data.CatchBits = cbit;
        }
        catch { }
        var buf = new byte[6 * 100];
        if (!ReadBytes(PartyBase, buf, buf.Length))
        {
            Status = "读取失败";
            // a single bad read happens mid-battle; keep showing the last good party
            if (++failCount >= 6) { PartyBase = -1; HardReset(); }
            return false;
        }
        var parsed = new List<Mon>();
        for (int i = 0; i < 6; i++)
        {
            Mon m;
            if (!ParseMon(buf, i * 100, out m)) break;
            parsed.Add(m);
        }
        if (parsed.Count == 0)
        {
            // valid empty party at the configured layout = new game before the starter
            if (PartyBase >= 0 && PartyBase - AllocationBaseOf(PartyBase) == OffParty)
            {
                Party = parsed;
                failCount = 0;
                Status = "队伍为空（还没有宝可梦）";
                return true;
            }
            if (++failCount >= 6) { PartyBase = -1; HardReset(); }
            return false;
        }
        Party = parsed;
        failCount = 0;
        Status = "";
        return true;
    }

    public static byte[] EnemyRaw;

    public static void ApplyOffsets(int party, int enemy, int level, int pos)
    {
        OffParty = party; OffEnemy = enemy; OffLevel = level; OffPos = pos;
        PartyBase = -1;
        Party = new List<Mon>();
        Enemy = null; EnemyRaw = null;
    }

    public static void RefreshEnemy()
    {
        if (PartyBase < 0) return;
        var probe = new byte[100];
        if (!ReadBytes(PartyBase + OffEnemy, probe, 100)) { Enemy = null; EnemyRaw = null; return; }
        Mon m;
        if (!ParseMon(probe, 0, out m)) { Enemy = null; EnemyRaw = null; Enemy2 = null; return; }
        Enemy = m;
        EnemyRaw = probe;

        Enemy2 = null;
        var probe2 = new byte[100];
        if (ReadBytes(PartyBase + OffEnemy + 100, probe2, 100))
        {
            Mon m2;
            // a real second opponent must be a different Pokémon; a duplicated record is a
            // leftover of an older battle and must not spawn a phantom window
            if (ParseMon(probe2, 0, out m2) && m2.Hp > 0 && m2.Level > 0 && m2.Pid != Enemy.Pid) Enemy2 = m2;
        }

        // the whole opposing team, so the window can list the ones still on the bench
        EnemyParty = new List<Mon>();
        for (int s = 0; s < 6; s++)
        {
            var eb = new byte[100];
            if (!ReadBytes(PartyBase + OffEnemy + s * 100, eb, 100)) break;
            Mon em;
            if (!ParseMon(eb, 0, out em)) continue;
            EnemyParty.Add(em);
        }
        if (EnemySelect >= EnemyParty.Count) EnemySelect = 0;

        EnemySlot = -1; EnemySlotB = -1;
        if (BattleBase > 0)
        {
            var bb = new byte[0x400];
            if (ReadBytes(BattleBase, bb, bb.Length))
                for (int k = 0; k < 2; k++)
                {
                    int i = k == 0 ? 1 : 3;
                    int sp = bb[i * 0x58] | (bb[i * 0x58 + 1] << 8);
                    int hp = bb[i * 0x58 + 0x28] | (bb[i * 0x58 + 0x29] << 8);
                    if (sp < 1 || sp > 0x19B || hp <= 0) continue;
                    int idx = -1;
                    for (int ei = 0; ei < EnemyParty.Count; ei++)
                        if (EnemyParty[ei].Code == sp) { idx = ei; break; }
                    if (idx < 0) continue;
                    if (k == 0) EnemySlot = idx; else EnemySlotB = idx;
                }
            if (EnemySlotB == EnemySlot) EnemySlotB = -1;
        }

        int onField = -1;
        if (EnemySlot >= 0 && EnemySlot < EnemyParty.Count) onField = EnemySlot;
        else
            for (int ei = 0; ei < EnemyParty.Count; ei++)
                if (EnemyParty[ei].Hp > 0) { onField = ei; break; }
        if (onField >= 0)
        {
            if (!EnemySelectManual || onField != lastOnField)
            {
                EnemySelect = onField;
                EnemySelectManual = false;
            }
            lastOnField = onField;
        }
        Enemy = ViewEnemy();
        if (EnemySlotB >= 0 && EnemySlotB < EnemyParty.Count) Enemy2 = EnemyParty[EnemySlotB];
        else if (EnemyActive < 2) Enemy2 = null;
    }

    // gBattleMons: 4 BattlePokemon records of 0x58 bytes; battler 0 player, 1 opponent,
    // 2 player partner, 3 opponent partner. +0x00 species, +0x28 hp, +0x2A level, +0x2C maxhp.
    static bool FindBattle()
    {
        if (Party.Count == 0) return false;
        long alloc = AllocationBaseOf(PartyBase);
        if (alloc < 0) return false;
        var buf = new byte[0x40000];
        if (!ReadBytes(alloc, buf, buf.Length)) return false;
        for (int o = 0; o + 0x400 < buf.Length; o += 4)
        {
            int sp0 = buf[o] | (buf[o + 1] << 8);
            int lv0 = buf[o + 0x2A];
            bool anchor = false;
            for (int pi = 0; pi < Party.Count; pi++)
                if (Party[pi].Code == sp0 && Party[pi].Level == lv0) { anchor = true; break; }
            if (!anchor) continue;
            int sp2 = buf[o + 0x58] | (buf[o + 0x59] << 8);
            if (sp2 < 1 || sp2 > 0x19B) continue;
            int lv2 = buf[o + 0x82];
            if (lv2 < 1 || lv2 > 100) continue;
            int hp2 = buf[o + 0x80] | (buf[o + 0x81] << 8);
            int mx2 = buf[o + 0x84] | (buf[o + 0x85] << 8);
            if (mx2 < 1 || hp2 > mx2) continue;
            BattleBase = alloc + o;
            return true;
        }
        return false;
    }

    public static void RefreshBattle()
    {
        if (Party.Count == 0) { BattleBase = -1; EnemyActive = 0; return; }
        if (BattleBase < 0 && !FindBattle()) { EnemyActive = 0; return; }
        var b = new byte[0x400];
        if (!ReadBytes(BattleBase, b, b.Length)) { BattleBase = -1; EnemyActive = 0; return; }
        int n = 0;
        for (int k = 0; k < 2; k++)
        {
            int i = k == 0 ? 1 : 3;
            int sp = b[i * 0x58] | (b[i * 0x58 + 1] << 8);
            int hp = b[i * 0x58 + 0x28] | (b[i * 0x58 + 0x29] << 8);
            if (sp >= 1 && sp <= 0x19B && hp > 0) n++;
        }
        EnemyActive = n;

        PlayerSlotA = -1; PlayerSlotB = -1;
        for (int k = 0; k < 2; k++)
        {
            int i = k == 0 ? 0 : 2;
            int sp = b[i * 0x58] | (b[i * 0x58 + 1] << 8);
            int hp = b[i * 0x58 + 0x28] | (b[i * 0x58 + 0x29] << 8);
            int lv = b[i * 0x58 + 0x2A];
            if (sp < 1 || sp > 0x19B || hp <= 0) continue;
            int found = -1, loose = -1;
            for (int pi = 0; pi < Party.Count; pi++)
            {
                if (Party[pi].Code != sp) continue;
                if (loose < 0 && Party[pi].Hp > 0) loose = pi;
                if (Party[pi].Level == lv) { found = pi; break; }
            }
            if (found < 0) found = loose;
            if (found < 0) continue;
            if (k == 0) PlayerSlotA = found; else PlayerSlotB = found;
            if (PlayerSlotA == PlayerSlotB) PlayerSlotB = -1;
        }
    }

    public static Mon ViewEnemy()
    {
        if (EnemyParty == null || EnemyParty.Count == 0) return Enemy;
        if (EnemySelect < 0 || EnemySelect >= EnemyParty.Count) return EnemyParty[0];
        return EnemyParty[EnemySelect];
    }

    static bool ParseBoxMon(byte[] b, int o, out Mon m)
    {
        m = null;
        if (o + 80 > b.Length) return false;
        uint pid = U32(b, o), otid = U32(b, o + 4);
        if (pid == 0) return false;
        uint key = pid ^ otid;
        var dec = new byte[48];
        for (int i = 0; i < 12; i++)
        {
            uint w = U32(b, o + 0x20 + i * 4) ^ key;
            dec[i * 4] = (byte)w; dec[i * 4 + 1] = (byte)(w >> 8);
            dec[i * 4 + 2] = (byte)(w >> 16); dec[i * 4 + 3] = (byte)(w >> 24);
        }
        ushort sum = 0;
        for (int i = 0; i < 24; i++) sum += (ushort)U16(dec, i * 2);
        if (sum != U16(b, o + 0x1C)) return false;
        var ord = Order[pid % 24];
        int gp = Array.IndexOf(ord, 0) * 12, ap = Array.IndexOf(ord, 1) * 12,
            ep = Array.IndexOf(ord, 2) * 12, mp = Array.IndexOf(ord, 3) * 12;
        int code = U16(dec, gp);
        if (code < 1 || code > 0x19B) return false;
        var mm = new Mon();
        mm.Pid = pid; mm.Code = code; mm.Nature = (int)(pid % 25);
        mm.Item = U16(dec, gp + 2);
        uint exp = U32(dec, gp + 4);
        mm.Exp = exp;
        int rate;
        if (!Data.Growth.TryGetValue(code, out rate)) rate = 2;
        mm.Level = Data.LevelFromExp(rate, exp);
        for (int i = 0; i < 4; i++) mm.Moves4[i] = U16(dec, ap + i * 2);
        for (int i = 0; i < 4; i++) mm.Pp4[i] = dec[ap + 8 + i];
        for (int i = 0; i < 6; i++) mm.Ev[i] = dec[ep + i];
        int ivw = U16(dec, mp + 4) | (U16(dec, mp + 6) << 16);
        for (int i = 0; i < 6; i++) mm.Iv[i] = (ivw >> (i * 5)) & 31;
        mm.AbilSlot = (U16(dec, mp + 6) >> 15) & 1;
        m = mm;
        return true;
    }

    public static void BoxLog(string msg)
    {
        try
        {
            System.IO.File.AppendAllText(System.IO.Path.Combine(Application.StartupPath, "hud_box.log"),
                DateTime.Now.ToString("HH:mm:ss") + " " + msg + "\r\n");
        }
        catch { }
    }

    public const int BoxCacheBytes = 14 * 30 * 80;
    static string CachePath
    {
        get { return System.IO.Path.Combine(Application.StartupPath, "hud_boxes.bin"); }
    }

    static void SaveBoxesToCache(byte[] raw, int total)
    {
        try
        {
            if (raw == null || raw.Length < BoxCacheBytes) return;
            if (total <= 0) return;
            var d = new byte[BoxCacheBytes + 8];
            d[0] = 0x58; d[1] = 0x4F; d[2] = 0x42; d[3] = 0x50;   // "XOBP"
            Array.Copy(raw, 0, d, 8, BoxCacheBytes);
            System.IO.File.WriteAllBytes(CachePath, d);
        }
        catch { }
    }

    public static void DropStaleCache()
    {
        try
        {
            if (SavPath.Length == 0 || !System.IO.File.Exists(SavPath)) return;
            if (!System.IO.File.Exists(CachePath)) return;
            if (System.IO.File.GetLastWriteTime(SavPath) > System.IO.File.GetLastWriteTime(CachePath).AddSeconds(1))
                System.IO.File.Delete(CachePath);
        }
        catch { }
    }

    public static bool LoadCachedBoxes()
    {
        try
        {
            if (!System.IO.File.Exists(CachePath)) return false;
            var d = System.IO.File.ReadAllBytes(CachePath);
            if (d.Length != BoxCacheBytes + 8) return false;
            if (d[0] != 0x58 || d[1] != 0x4F || d[2] != 0x42 || d[3] != 0x50) return false;
            var raw = new byte[BoxCacheBytes];
            Array.Copy(d, 8, raw, 0, BoxCacheBytes);
            int total = 0;
            for (int bx = 0; bx < 14; bx++)
            {
                var list = new System.Collections.Generic.List<Mon>();
                for (int i = 0; i < 30; i++)
                {
                    Mon m;
                    if (ParseBoxMon(raw, (bx * 30 + i) * 80, out m)) { m.Slot = i; list.Add(m); }
                }
                BoxMons[bx] = list;
                total += list.Count;
            }
            if (total == 0) return false;
            BoxSource = "cache";
            return true;
        }
        catch { return false; }
    }

    static bool LoadBoxesFromSave()
    {
        try { return LoadBoxesFromSaveInner(); }
        catch (Exception ex) { BoxLog("save fallback exception: " + ex.GetType().Name + ": " + ex.Message); return false; }
    }

    static bool LoadBoxesFromSaveInner()
    {
        if (SavPath == null || SavPath.Length == 0 || !System.IO.File.Exists(SavPath))
        {
            BoxLog("save fallback: no sav path (" + (SavPath == null ? "null" : SavPath) + ")");
            return false;
        }
        DateTime stamp;
        try { stamp = System.IO.File.GetLastWriteTime(SavPath); } catch { return false; }
        if (stamp == saveStamp && BoxMons[0] != null && BoxMons[0].Count > 0) return true;
        byte[] d;
        try
        {
            using (var fs = new System.IO.FileStream(SavPath, System.IO.FileMode.Open,
                       System.IO.FileAccess.Read, System.IO.FileShare.ReadWrite))
            {
                d = new byte[fs.Length];
                int got = 0;
                while (got < d.Length)
                {
                    int n = fs.Read(d, got, d.Length - got);
                    if (n <= 0) break;
                    got += n;
                }
                if (got != d.Length) return false;
            }
        }
        catch (Exception ex) { BoxLog("read sav failed: " + ex.Message); return false; }
        if (d.Length < 14 * 0x1000 * 2) return false;

        int bestSlot = -1;
        uint bestCnt = 0;
        for (int slot = 0; slot < 2; slot++)
        {
            int off0 = slot * 14 * 0x1000;
            if (U32(d, off0 + 0xFF8) != 0x08012025) continue;
            uint cnt = U32(d, off0 + 0xFFC);
            if (bestSlot < 0 || cnt > bestCnt) { bestSlot = slot; bestCnt = cnt; }
        }
        if (bestSlot < 0) { BoxLog("save fallback: no valid slot"); return false; }

        var parts = new byte[14][];
        for (int sid = 0; sid < 14; sid++)
        {
            int off = bestSlot * 14 * 0x1000 + sid * 0x1000;
            if (U32(d, off + 0xFF8) != 0x08012025) return false;
            int id = U16(d, off + 0xFF4);
            if (id < 0 || id > 13) return false;
            var part = new byte[0xFF4];
            Array.Copy(d, off, part, 0, 0xFF4);
            parts[id] = part;
        }

        const int CHUNK = 0xFF4;
        var blob = new byte[9 * CHUNK];
        for (int i = 0; i < 9; i++) Array.Copy(parts[5 + i], 0, blob, i * CHUNK, CHUNK);

        var phaseCount = new int[80];
        for (int o = 0; o + 80 <= blob.Length; o += 4)
        {
            Mon tmp;
            if (ParseBoxMon(blob, o, out tmp)) phaseCount[o % 80]++;
        }
        int phase = 0;
        for (int i = 1; i < 80; i++) if (phaseCount[i] > phaseCount[phase]) phase = i;
        if (phaseCount[phase] < 1) { BoxLog("save fallback: no records in storage blob"); return false; }

        int found = -1;
        for (int o = phase; o + 30 * 80 <= blob.Length; o += 80)
        {
            int mon = 0;
            bool ok = true;
            for (int i = 0; i < 30; i++)
            {
                int so = o + i * 80;
                if (U32(blob, so) == 0 && U32(blob, so + 4) == 0) continue;
                Mon tmp;
                if (!ParseBoxMon(blob, so, out tmp)) { ok = false; break; }
                mon++;
            }
            if (ok && mon >= 1) { found = o; break; }
        }
        if (found < 0) { BoxLog("save fallback: no 30-slot window"); return false; }

        for (int bx = 0; bx < 14; bx++)
        {
            var list = new System.Collections.Generic.List<Mon>();
            for (int i = 0; i < 30; i++)
            {
                int so = found + (bx * 30 + i) * 80;
                if (so + 80 > blob.Length) break;
                Mon m;
                if (ParseBoxMon(blob, so, out m)) { m.Slot = i; list.Add(m); }
            }
            BoxMons[bx] = list;
        }
        saveStamp = stamp;
        BoxSource = "save";
        try
        {
            var rawc = new byte[BoxCacheBytes];
            for (int bx = 0; bx < 14; bx++)
                for (int i = 0; i < 30; i++)
                {
                    int dst = (bx * 30 + i) * 80;
                    if (dst + 80 > rawc.Length) break;
                    Array.Copy(blob, found + (bx * 30 + i) * 80, rawc, dst, 80);
                }
            SaveBoxesToCache(rawc, 1);
        }
        catch { }
        BoxLog("save fallback: loaded from " + SavPath + " base=0x" + found.ToString("X") + " first=" + (BoxMons[0] == null ? -1 : BoxMons[0].Count));
        return true;
    }

    static void EnsureSaveBoxes()
    {
        // re-reads only when the save file changed; load stamps are cached inside
        LoadBoxesFromSave();
    }

    static long FindBoxBase()
    {
        long ewram = PartyBase - OffParty;
        var mem = new byte[0x40000];
        if (!ReadBytes(ewram, mem, mem.Length)) return -1;

        // 1) find valid records to learn the 80-byte grid phase
        var phaseCount = new int[80];
        for (int o = 0; o + 80 <= mem.Length; o += 4)
        {
            Mon tmp;
            if (ParseBoxMon(mem, o, out tmp)) phaseCount[o % 80]++;
        }
        int phase = 0;
        for (int i = 1; i < 80; i++) if (phaseCount[i] > phaseCount[phase]) phase = i;
        if (phaseCount[phase] < 2) return -1;

        // 2) walk the grid from the phase, find the longest run of good-or-empty slots;
        //    the PC storage array starts where that run starts (box 1, slot 0)
        int slots = (mem.Length - phase) / 80;
        var good = new bool[slots];
        var hasMon = new bool[slots];
        for (int i = 0; i < slots; i++)
        {
            int so = phase + i * 80;
            uint pid = U32(mem, so), otid = U32(mem, so + 4);
            if (pid == 0 && otid == 0) { good[i] = true; continue; }
            Mon tmp;
            if (ParseBoxMon(mem, so, out tmp)) { good[i] = true; hasMon[i] = true; }
        }
        int bestStart = -1, bestLen = 0, runStart = -1, runLen = 0, runMon = 0;
        for (int i = 0; i <= slots; i++)
        {
            if (i < slots && good[i])
            {
                if (runStart < 0) { runStart = i; runLen = 0; runMon = 0; }
                runLen++;
                if (hasMon[i]) runMon++;
            }
            else if (runStart >= 0)
            {
                if (runLen >= 30 && runMon >= 2 && runLen > bestLen) { bestStart = runStart; bestLen = runLen; }
                runStart = -1; runLen = 0; runMon = 0;
            }
        }
        if (bestStart < 0) return -1;
        return ewram + phase + bestStart * 80;
    }

    public static void RefreshBoxes()
    {
        if (BoxMons[0] == null)
        {
            if (!LoadCachedBoxes()) LoadBoxesFromSave();
        }
        if (PartyBase < 0) { BoxesFresh = false; EnsureSaveBoxes(); return; }
        if (BoxBase < 0) BoxBase = FindBoxBase();
        if (BoxBase < 0) { BoxesFresh = false; EnsureSaveBoxes(); return; }
        long start = BoxBase;
        var buf = new byte[14 * 30 * 80];
        if (!ReadBytes(start, buf, buf.Length)) { BoxBase = -1; BoxesFresh = false; EnsureSaveBoxes(); return; }
        var parsed = new System.Collections.Generic.List<Mon>[14];
        int total = 0;
        for (int bx = 0; bx < 14; bx++)
        {
            var list = new System.Collections.Generic.List<Mon>();
            for (int i = 0; i < 30; i++)
            {
                Mon m;
                if (ParseBoxMon(buf, (bx * 30 + i) * 80, out m)) { m.Slot = i; list.Add(m); }
            }
            parsed[bx] = list;
            total += list.Count;
        }
        if (total == 0)
        {
            // an empty read is almost always a wrong base: keep whatever we have
            BoxesFresh = false;
            BoxBase = -1;
            EnsureSaveBoxes();
            return;
        }
        for (int bx = 0; bx < 14; bx++) BoxMons[bx] = parsed[bx];
        BoxesFresh = true;
        BoxSource = "live";
        SaveBoxesToCache(buf, total);
    }

    public static bool IsCaught(int code)
    {
        var bits = Data.CatchBits;
        if (bits == null) return false;
        int di;
        if (!Data.DexIdx.TryGetValue(code, out di) || di <= 0) return false;
        int bit = di - 1;
        if (bit < 0 || bit / 8 >= bits.Length) return false;
        return ((bits[bit / 8] >> (bit % 8)) & 1) == 1;
    }

    public static bool ReadPos(out int x, out int y)
    {
        x = y = -1;
        if (PartyBase <= 0) return false;
        var b = new byte[4];
        if (!ReadBytes(PartyBase + OffPos, b, 4)) return false;
        x = b[0] | (b[1] << 8);
        y = b[2] | (b[3] << 8);
        return true;
    }

    static int FindPid()
    {
        foreach (var p in System.Diagnostics.Process.GetProcessesByName(ProcName))
            return p.Id;
        return 0;
    }

    public static string MatchupBadge(Mon m, out double mult, out int kind)
    {
        mult = 1; kind = -1;
        if (Enemy == null || !FightActive) return "";
        string mine = Data.TypeOf(m.Code), theirs = Data.TypeOf(Enemy.Code);
        if (mine == "?" || theirs == "?") return "";
        double own = 0, foe = 0;
        foreach (var t in mine.Split('/')) own = Math.Max(own, Data.Eff(t, theirs));
        foreach (var t in theirs.Split('/')) foe = Math.Max(foe, Data.Eff(t, mine));
        if (own >= 2 && own >= foe) { mult = own; kind = 0; return "克制"; }
        if (foe >= 2) { mult = foe; kind = 1; return "被克制"; }
        double bestMove = 0;
        foreach (var mid in m.Moves4)
        {
            if (mid == 0 || !Data.Moves.ContainsKey(mid)) continue;
            var mv = Data.Moves[mid];
            if (mv[3] == "变") continue;
            double e = Data.Eff(mv[2], theirs);
            if (e > bestMove) bestMove = e;
        }
        if (bestMove >= 2) { mult = bestMove; kind = 2; return "招式克制"; }
        return "";
    }
    public static string MultText(double v)
    {
        if (v == 4) return "×4";
        if (v == 2) return "×2";
        if (v == 0.25) return "×0.25";
        if (v == 0.5) return "×0.5";
        return "×" + v.ToString("0.##");
    }
    public static Color BadgeColor(int kind)
    {
        if (kind == 0) return Color.FromArgb(126, 224, 168);
        if (kind == 1) return Color.FromArgb(240, 110, 110);
        if (kind == 2) return Color.FromArgb(255, 203, 107);
        return Color.FromArgb(170, 178, 194);
    }
    public static Color StatColor(string s)
    {
        if (s.StartsWith("速度")) return Color.FromArgb(96, 170, 255);
        if (s.StartsWith("特攻") || s.StartsWith("特防")) return Color.FromArgb(190, 140, 240);
        if (s.StartsWith("物攻") || s.StartsWith("物防")) return Color.FromArgb(240, 110, 110);
        if (s.StartsWith("HP")) return Color.FromArgb(120, 220, 150);
        return Color.FromArgb(170, 178, 194);
    }
}

class Theme
{
    public static readonly Color Bg = Color.FromArgb(236, 223, 194);
    public static readonly Color Panel = Color.FromArgb(200, 70, 47);
    public static readonly Color Line = Color.FromArgb(122, 96, 62);
    public static readonly Color Text = Color.FromArgb(59, 48, 37);
    public static readonly Color ItemName = Color.FromArgb(58, 108, 178);
    public static readonly Color Dim = Color.FromArgb(124, 106, 82);
    public static readonly Color Accent = Color.FromArgb(59, 114, 196);
    public static readonly Color Good = Color.FromArgb(64, 150, 74);
    public static readonly Color Warn = Color.FromArgb(214, 145, 30);
    public static readonly Color Bad = Color.FromArgb(196, 66, 48);
    public static readonly Color Card = Color.FromArgb(252, 245, 226);
    public static readonly Color Track = Color.FromArgb(216, 201, 168);
    public static readonly Font FName = new Font("Microsoft YaHei", 10.5f, FontStyle.Bold);
    public static readonly Font FSmall = new Font("Microsoft YaHei", 8.5f);
    public static readonly Font FTitle = new Font("Microsoft YaHei", 9.5f, FontStyle.Bold);
    public static readonly Font FChip = new Font("Microsoft YaHei", 7.5f, FontStyle.Bold);
    public static readonly Font FNum = new Font("Consolas", 8.5f);
    public static readonly Font FStar = new Font("Microsoft YaHei", 10.5f);

    public static GraphicsPath Round(Rectangle r, int rad)
    {
        var path = new GraphicsPath();
        int d = rad * 2;
        if (d <= 0 || r.Width <= d || r.Height <= d) { path.AddRectangle(r); return path; }
        path.AddArc(r.X, r.Y, d, d, 180, 90);
        path.AddArc(r.Right - d, r.Y, d, d, 270, 90);
        path.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
        path.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
        path.CloseFigure();
        return path;
    }
    public static void FillRound(Graphics g, Color c, Rectangle r, int rad)
    {
        using (var path = Round(r, rad)) using (var b = new SolidBrush(c)) g.FillPath(b, path);
    }
    public static void StrokeRound(Graphics g, Color c, Rectangle r, int rad, float w)
    {
        using (var path = Round(r, rad)) using (var pen = new Pen(c, w)) g.DrawPath(pen, path);
    }
    public static Color TypeColor(string t)
    {
        switch (t)
        {
            case "一般": return Color.FromArgb(168, 168, 120);
            case "格斗": return Color.FromArgb(192, 48, 40);
            case "飞行": return Color.FromArgb(168, 144, 240);
            case "毒": return Color.FromArgb(160, 64, 160);
            case "地面": return Color.FromArgb(214, 178, 88);
            case "岩石": return Color.FromArgb(184, 160, 56);
            case "虫": return Color.FromArgb(152, 168, 24);
            case "幽灵": return Color.FromArgb(112, 88, 152);
            case "钢": return Color.FromArgb(160, 160, 190);
            case "火": return Color.FromArgb(240, 128, 48);
            case "水": return Color.FromArgb(104, 144, 240);
            case "草": return Color.FromArgb(104, 184, 64);
            case "电": return Color.FromArgb(232, 192, 40);
            case "超能": return Color.FromArgb(248, 88, 136);
            case "冰": return Color.FromArgb(120, 200, 200);
            case "龙": return Color.FromArgb(112, 56, 248);
            case "恶": return Color.FromArgb(112, 88, 72);
            case "妖精": return Color.FromArgb(238, 153, 172);
            default: return Color.FromArgb(150, 150, 140);
        }
    }
    public static float TypeChip(Graphics g, string type, float x, float y)
    {
        var sz = g.MeasureString(type, FChip);
        int w = (int)sz.Width + 10;
        var rect = new Rectangle((int)x, (int)y, w, 15);
        FillRound(g, TypeColor(type), rect, 5);
        using (var b = new SolidBrush(Color.White))
            g.DrawString(type, FChip, b, x + 5, y + 1);
        return w;
    }
    public static Color Blend(Color a, Color b, double t)
    {
        if (t < 0) t = 0;
        if (t > 1) t = 1;
        return Color.FromArgb(
            (int)(a.R + (b.R - a.R) * t),
            (int)(a.G + (b.G - a.G) * t),
            (int)(a.B + (b.B - a.B) * t));
    }

    public static Color PpColor(int rem, int max)
    {
        if (max <= 0) return Dim;
        double f = 1.0 - rem / (double)max;
        if (rem <= 0) f = 1.0;
        return Blend(Text, Bad, f);
    }

    public static float DrawStars(Graphics g, float x, float y, double stars)
    {
        float cell = g.MeasureString("★", FStar).Width * 0.82f;
        float cx = x;
        for (int i = 1; i <= 5; i++)
        {
            string ch; Color c;
            if (stars >= i) { ch = "★"; c = Color.FromArgb(226, 170, 40); }
            else if (stars >= i - 0.5) { ch = "★"; c = Color.FromArgb(240, 209, 120); }
            else { ch = "☆"; c = Color.FromArgb(186, 173, 143); }
            float gw = g.MeasureString(ch, FStar).Width;
            using (var b = new SolidBrush(c)) g.DrawString(ch, FStar, b, cx + (cell - gw) / 2f, y - 1);
            cx += cell;
        }
        return cx - x;
    }

    public static Color HpColor(int hp, int max)
    {
        if (max <= 0) return Bad;
        double r = (double)hp / max;
        if (r > 0.5) return Color.FromArgb(88, 190, 90);
        if (r > 0.2) return Color.FromArgb(230, 178, 48);
        return Color.FromArgb(214, 74, 48);
    }

    // bar + "cur/max" text; returns the total width used
    public static float DrawHpBar(Graphics g, float x, float y, int hp, int max, int barW)
    {
        var track = new Rectangle((int)x, (int)y + 2, barW, 9);
        FillRound(g, Color.FromArgb(206, 190, 160), track, 4);
        int w = max > 0 ? Math.Max(0, Math.Min(barW, hp * barW / max)) : 0;
        if (w > 0) FillRound(g, HpColor(hp, max), new Rectangle((int)x, (int)y + 2, w, 9), 4);
        StrokeRound(g, Color.FromArgb(150, 128, 96), track, 4, 1f);
        string txt = hp + "/" + max;
        using (var b = new SolidBrush(Text))
            g.DrawString(txt, FSmall, b, x + barW + 6, y);
        return barW + 6 + g.MeasureString(txt, FSmall).Width;
    }

    public static Color StatColor(string s)
    {
        if (s.StartsWith("速度")) return Color.FromArgb(58, 132, 210);
        if (s.StartsWith("特攻") || s.StartsWith("特防")) return Color.FromArgb(150, 92, 200);
        if (s.StartsWith("物攻") || s.StartsWith("物防")) return Color.FromArgb(198, 74, 60);
        if (s.StartsWith("HP")) return Color.FromArgb(64, 150, 74);
        return Dim;
    }
}

class PageBase : Panel
{
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern bool ReleaseCapture();
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, IntPtr l);

    public const string Title = "口袋妖怪漆黑的魅影 5.0EX+BW 修复版";
    public const string AppVersion = "__VERSION__";
    public static readonly string[] TabNames = { "队伍", "盒子", "速查", "设置" };
    public Hud Owner;
    public int ActiveTab;

    public PageBase()
    {
        DoubleBuffered = true;
        BackColor = Theme.Bg;
    }

    protected Rectangle TabRect(int i) { return new Rectangle(10 + i * 88, 31, 82, 26); }
    protected int ScrollPad { get { return VerticalScroll.Visible ? SystemInformation.VerticalScrollBarWidth : 0; } }
    protected Rectangle CloseRect() { return new Rectangle(Width - 40 - ScrollPad, 2, 28, 22); }
    protected Rectangle MinRect() { return new Rectangle(Width - 72 - ScrollPad, 2, 26, 22); }

    protected void PaintHeader(Graphics g) { PaintHeader(g, 0); }

    protected void PaintHeader(Graphics g, int yOffset)
    {
        var st0 = g.Save();
        g.TranslateTransform(0, yOffset);

        using (var br = new SolidBrush(Theme.Panel)) g.FillRectangle(br, 0, 0, Width, 60);

        // title row
        using (var br = new SolidBrush(Color.FromArgb(255, 244, 232)))
            g.DrawString("口袋妖怪漆黑的魅影 5.0EX+BW 修复版", Theme.FTitle, br, 14, 6);
        float tw = g.MeasureString("口袋妖怪漆黑的魅影 5.0EX+BW 修复版", Theme.FTitle).Width;
        using (var br = new SolidBrush(Color.FromArgb(240, 200, 184)))
            g.DrawString("HUD v" + AppVersion, Theme.FSmall, br, 14 + tw + 6, 9);
        using (var br = new SolidBrush(Color.FromArgb(240, 200, 184)))
        using (var sfq = new StringFormat())
        {
            sfq.Alignment = StringAlignment.Center;
            sfq.LineAlignment = StringAlignment.Center;
            g.DrawString("✕", Theme.FSmall, br, CloseRect(), sfq);
            g.DrawString("—", Theme.FSmall, br, MinRect(), sfq);
        }

        // tab row: text + underline for the active one
        for (int i = 0; i < TabNames.Length; i++)
        {
            var r = TabRect(i);
            bool on = i == ActiveTab;
            using (var sf = new StringFormat())
            using (var br = new SolidBrush(on ? Color.FromArgb(255, 246, 234) : Color.FromArgb(255, 214, 200)))
            {
                sf.Alignment = StringAlignment.Center;
                sf.LineAlignment = StringAlignment.Center;
                g.DrawString(TabNames[i], Theme.FTitle, br, r, sf);
            }
            if (on)
            {
                using (var br = new SolidBrush(Color.FromArgb(255, 246, 234)))
                    g.FillRectangle(br, r.X + 18, 57, r.Width - 36, 3);
            }
        }

        using (var br = new SolidBrush(Color.FromArgb(146, 46, 28))) g.FillRectangle(br, 0, 59, Width, 1);
        g.Restore(st0);
    }

    protected override void OnMouseDown(MouseEventArgs e)
    {
        base.OnMouseDown(e);
        if (e.Y >= 58) return;
        for (int i = 0; i < TabNames.Length; i++)
            if (TabRect(i).Contains(e.Location)) { if (Owner != null) Owner.SetTab(i); return; }
        if (CloseRect().Contains(e.Location)) { Application.Exit(); return; }
        if (MinRect().Contains(e.Location)) { if (Owner != null) Owner.MinimizeHud(); return; }
        ReleaseCapture();
        SendMessage(FindForm().Handle, 0xA1, (IntPtr)2, IntPtr.Zero);   // caption drag
    }
}

class MovePopupForm : Form
{
    public static MovePopupForm Current;

    public MovePopupForm(int code, int[] moves, int[] pp, int bonus)
    {
        FormBorderStyle = FormBorderStyle.None;
        ShowInTaskbar = false;
        TopMost = true;
        BackColor = Theme.Card;
        Width = 340; Height = 26 + 4 * 26 + 10;
        DoubleBuffered = true;
        Paint += (s2, e2) =>
        {
            var g = e2.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.Clear(Theme.Card);
            using (var pen = new Pen(Theme.Line, 1.2f)) g.DrawRectangle(pen, 0, 0, Width - 1, Height - 1);
            using (var text = new SolidBrush(Theme.Text))
            using (var dim = new SolidBrush(Theme.Dim))
            {
                g.DrawString(Data.MonName(code) + " 的招式", Theme.FSmall, dim, 10, 6);
                g.DrawString("PP", Theme.FSmall, dim, 268, 6);
                int y = 28;
                for (int mi = 0; mi < moves.Length; mi++)
                {
                    int mid = moves[mi];
                    if (mid == 0) continue;
                    string[] mv;
                    string nm = "#" + mid, tp = "?", pw = "-", cl = "-";
                    if (Data.Moves.TryGetValue(mid, out mv))
                    {
                        nm = mv[0]; tp = mv[2]; pw = mv[1]; cl = mv[3];
                        if (cl == "变") pw = "-";
                    }
                    g.DrawString(nm, Theme.FSmall, text, 10, y - 1);
                    float chipW = Theme.TypeChip(g, tp, 112, y - 2);
                    g.DrawString(pw, Theme.FSmall, dim, 112 + chipW + 8, y);
                    g.DrawString(cl, Theme.FSmall, dim, 236, y);
                    int rem = pp != null && mi < pp.Length ? pp[mi] : -1;
                    int mx2 = Data.MaxPP(mid, (bonus >> (mi * 2)) & 3);
                    if (rem >= 0)
                    {
                        using (var bpp = new SolidBrush(Theme.PpColor(rem, mx2 < 0 ? rem : mx2)))
                            g.DrawString(mx2 >= 0 ? rem + "/" + mx2 : rem.ToString(), Theme.FSmall, bpp, 268, y);
                    }
                    y += 26;
                }
            }
        };
        Deactivate += (s2, e2) => Close();
        FormClosed += (s2, e2) => { if (Current == this) Current = null; };
    }

    public static void ShowFor(int code, int[] moves, int[] pp, int bonus, Point screenRight)
    {
        if (Current != null && !Current.IsDisposed) Current.Close();
        var f = new MovePopupForm(code, moves, pp, bonus);
        f.StartPosition = FormStartPosition.Manual;
        f.Location = new Point(screenRight.X - f.Width - 8, screenRight.Y);
        Current = f;
        f.Show();
        f.Activate();
    }
}

class PartyPanel : PageBase
{
    readonly List<Rectangle> cardRects = new List<Rectangle>();
    readonly List<int> cardMon = new List<int>();

    public PartyPanel() { AutoScroll = true; }

    protected override void OnMouseDown(MouseEventArgs e)
    {
        // card buttons: 详细 / 招式 (rects are in scrolled content coordinates)
        var hit = new Point(e.X, e.Y - AutoScrollPosition.Y);
        for (int i = 0; i + 2 < cardRects.Count; i += 3)
        {
            var bDetail = cardRects[i + 1];
            var bMoves = cardRects[i + 2];
            if (bDetail.Contains(hit))
            {
                int idx = cardMon[i];
                if (idx >= 0 && idx < Bridge.Party.Count)
                {
                    int code = Bridge.Party[idx].Code;
                    if (DexDetailForm.Current != null && !DexDetailForm.Current.IsDisposed)
                    {
                        DexDetailForm.Current.SetCode(code);
                        DexDetailForm.Current.Activate();
                    }
                    else
                    {
                        var f = new DexDetailForm(code);
                        DexDetailForm.Current = f;
                        f.StartPosition = FormStartPosition.Manual;
                        var cp = Cursor.Position;
                        f.Location = new Point(cp.X - f.Width - 12, cp.Y - 24);
                        f.Show(this);
                    }
                }
                return;
            }
            if (bMoves.Contains(hit))
            {
                int idx = cardMon[i];
                if (idx >= 0 && idx < Bridge.Party.Count)
                {
                    var mon = Bridge.Party[idx];
                    var scr = PointToScreen(new Point(bMoves.X, bMoves.Y));
                    MovePopupForm.ShowFor(mon.Code, mon.Moves4, mon.Pp4, mon.PpBonus, scr);
                }
                return;
            }
        }

        base.OnMouseDown(e);
    }


    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.Clear(Theme.Bg);
        PaintHeader(g);
        var stc = g.Save();
        g.SetClip(new Rectangle(0, 60, Width, Math.Max(0, Height - 60)));
        g.TranslateTransform(0, AutoScrollPosition.Y);
        int y = 72;
        if (Bridge.Party.Count == 0)
        {
            using (var br = new SolidBrush(Theme.Dim))
                g.DrawString(Bridge.Status == "" ? "读取中…" : Bridge.Status, Theme.FSmall, br, 14, y);
            return;
        }
        cardRects.Clear(); cardMon.Clear();
        using (var brText = new SolidBrush(Theme.Text))
        using (var brDim = new SolidBrush(Theme.Dim))
        {
            int slotNo = 0;
            foreach (var m in Bridge.Party)
            {
                slotNo++;
                // base stats of the current evolution stage
                int[] bs;
                if (!Data.BaseStats.TryGetValue(m.Code, out bs))
                    bs = new[] { 0, 0, 0, 0, 0, 0 };
                int[] cur = new int[] { m.MaxHp, m.Atk, m.Def, m.Spe, m.Spa, m.Spd };
                string ivTxt = "能力值  " + StatBlock(Data.StatShort, cur);
                string bsTxt = "种族值  " + StatBlock(Data.StatShort, bs);
                float w1 = g.MeasureString(ivTxt, Theme.FSmall).Width;
                float w2 = g.MeasureString(bsTxt, Theme.FSmall).Width;
                bool wrap = 20 + w1 + 18 + w2 > Width - 40;
                int cardH = wrap ? 116 : 98;

                var card = new Rectangle(8, y, Width - 24, cardH);
                Theme.FillRound(g, Theme.Card, card, 10);
                Theme.StrokeRound(g, Theme.Line, card, 10, 1.4f);
                cardRects.Add(card);
                cardMon.Add(slotNo - 1);
                var bDetail = new Rectangle(card.Right - 56, card.Y + 48, 46, 22);
                var bMoves = new Rectangle(card.Right - 56, card.Y + 72, 46, 22);
                foreach (var bb in new[] { bDetail, bMoves })
                {
                    Theme.FillRound(g, Theme.Panel, bb, 6);
                    using (var sf = new StringFormat())
                    using (var bw = new SolidBrush(Color.White))
                    {
                        sf.Alignment = StringAlignment.Center;
                        sf.LineAlignment = StringAlignment.Center;
                        g.DrawString(bb == bDetail ? "详细" : "招式", Theme.FSmall, bw, bb, sf);
                    }
                }
                cardRects.Add(bDetail); cardMon.Add(slotNo - 1);
                cardRects.Add(bMoves); cardMon.Add(slotNo - 1);


                int cy = y + 6;
                float hpLabelX = 0;
                string nameLine = slotNo + "号位 " + Data.MonName(m.Code) + "  Lv" + m.Level;
                string nmOnly = Data.MonName(m.Code);
                string lvOnly = "Lv" + m.Level;
                float nameEnd;
                if (m.Shiny)
                {
                    using (var bGold = new SolidBrush(Color.FromArgb(214, 150, 30)))
                        g.DrawString(nmOnly, Theme.FName, bGold, card.X + 10, cy);
                    float nmW = g.MeasureString(nmOnly, Theme.FName).Width;
                    var tag = "闪光";
                    var tagSz = g.MeasureString(tag, Theme.FChip);
                    var tagRect = new Rectangle((int)(card.X + 10 + nmW + 6), (int)cy + 1,
                                                (int)tagSz.Width + 10, 17);
                    Theme.FillRound(g, Color.FromArgb(238, 178, 48), tagRect, 6);
                    using (var b = new SolidBrush(Color.White))
                        g.DrawString(tag, Theme.FChip, b, tagRect.X + 5, tagRect.Y + 1);
                    nameEnd = tagRect.Right + 6;
                    g.DrawString(lvOnly, Theme.FName, brText, nameEnd, cy);
                    nameEnd += g.MeasureString(lvOnly, Theme.FName).Width;
                }
                else
                {
                    g.DrawString(nameLine, Theme.FName, brText, card.X + 10, cy);
                    nameEnd = card.X + 10 + g.MeasureString(nameLine, Theme.FName).Width;
                }
                string hpTxt = m.Hp + "/" + m.MaxHp;
                float hpTxtW = g.MeasureString(hpTxt, Theme.FSmall).Width;
                float hpRight = card.Right - 14;
                float hpTxtX = hpRight - hpTxtW;
                int hpBarW = 82;
                float hpBarX = hpTxtX - hpBarW - 6;
                float hpLblW = g.MeasureString("HP", Theme.FSmall).Width;
                hpLabelX = hpBarX - hpLblW - 6;
                using (var b = new SolidBrush(Theme.Dim))
                    g.DrawString("HP", Theme.FSmall, b, hpLabelX, cy + 1);
                Theme.DrawHpBar(g, hpBarX, cy + 1, m.Hp, m.MaxHp, hpBarW);

                // EXP bar + persistent status, right after the level
                float rowX = nameEnd + 8;
                int growRate;
                if (Data.Growth.TryGetValue(m.Code, out growRate))
                {
                    long lo = Data.ExpForLevel(growRate, m.Level);
                    long hi = Data.ExpForLevel(growRate, m.Level + 1);
                    double frac = hi > lo ? (m.Exp - lo) / (double)(hi - lo) : 0;
                    if (frac < 0) frac = 0;
                    if (frac > 1) frac = 1;
                    var barR = new Rectangle((int)rowX, (int)cy + 7, 64, 6);
                    Theme.FillRound(g, Color.FromArgb(226, 218, 198), barR, 3);
                    int fillW = (int)(barR.Width * frac);
                    if (fillW > 2)
                        Theme.FillRound(g, Color.FromArgb(118, 168, 226), new Rectangle(barR.X, barR.Y, fillW, barR.Height), 3);
                    long curExp = m.Exp - lo;
                    if (curExp < 0) curExp = 0;
                    string expTxt = m.Level >= 100 ? "MAX" : curExp + "/" + (hi - lo);
                    using (var be = new SolidBrush(Theme.Dim))
                        g.DrawString(expTxt, Theme.FSmall, be, barR.Right + 4, cy);
                    rowX = barR.Right + 4 + g.MeasureString(expTxt, Theme.FSmall).Width + 4;
                }
                foreach (var stTxt2 in Data.StatusList(m.Status))
                {
                    var ss = g.MeasureString(stTxt2, Theme.FChip);
                    var srect = new Rectangle((int)rowX, (int)cy + 1, (int)ss.Width + 8, 17);
                    Theme.FillRound(g, Data.StatusColor(stTxt2), srect, 5);
                    using (var sb2 = new SolidBrush(Color.White))
                        g.DrawString(stTxt2, Theme.FChip, sb2, srect.X + 4, srect.Y + 1);
                    rowX = srect.Right + 4;
                }

                double mult; int kind;
                string badge = Bridge.MatchupBadge(m, out mult, out kind);
                if (badge.Length > 0)
                {
                    string txt = badge + Bridge.MultText(mult);
                    var sz = g.MeasureString(txt, Theme.FChip);
                    var chip = new Rectangle((int)(rowX + 2), cy + 1, (int)sz.Width + 10, 17);
                    Theme.FillRound(g, Bridge.BadgeColor(kind), chip, 6);
                    using (var b = new SolidBrush(Color.White))
                        g.DrawString(txt, Theme.FChip, b, chip.X + 5, chip.Y + 1);
                }
                cy += 24;

                float tx = card.X + 10;
                foreach (var tp in Data.TypeOf(m.Code).Split('/'))
                    tx += Theme.TypeChip(g, tp, tx, cy) + 4;
                var nat = Data.Natures[m.Nature];
                string natTxt = (nat[1] == "" && nat[2] == "") ? nat[0] : nat[0] + "+" + nat[1] + "−" + nat[2];
                int score = Data.ScoreMon(m);
                double st = Math.Max(0.5, Math.Min(5.0, score / 20.0 + Data.BuildBonus(m.Code)));
                string stTxt = "(" + st.ToString("0.0") + ")";
                float starCell = g.MeasureString("★", Theme.FStar).Width * 0.82f;
                float stLabelW = g.MeasureString(stTxt, Theme.FSmall).Width;

                string itemTxt = "携带 " + Data.ItemLabel(m.Item);
                float itemW = g.MeasureString(itemTxt, Theme.FSmall).Width;
                float starX = card.Right - 64 - (starCell * 5f + 3 + stLabelW);   // keep clear of the buttons
                float itemX = card.Right - 420;                                  // moved left, fixed column
                {
                    string lbl = "携带 ";
                    float lw = g.MeasureString(lbl, Theme.FSmall).Width;
                    using (var b = new SolidBrush(Theme.Dim))
                        g.DrawString(lbl, Theme.FSmall, b, itemX, cy + 1);
                    using (var b = new SolidBrush(Theme.ItemName))
                        g.DrawString(Data.ItemLabel(m.Item), Theme.FSmall, b, itemX + lw, cy + 1);
                }

                string abilTxt = natTxt + "  特性 " + Data.AbilName(m.Code, m.AbilSlot);
                float abilX = tx + 6;
                using (var sf2 = new StringFormat())
                {
                    sf2.Trimming = StringTrimming.EllipsisCharacter;
                    sf2.FormatFlags = StringFormatFlags.NoWrap;
                    g.DrawString(abilTxt, Theme.FSmall, brDim,
                        new RectangleF(abilX, cy + 1, Math.Max(30, itemX - abilX - 8), 16), sf2);
                }
                if (Data.ShowAi && Data.IsRecommended(m))
                {
                    float bx = abilX + g.MeasureString(abilTxt, Theme.FSmall).Width - 1f;
                    if (bx + 44 < itemX)
                    {
                        using (var b = new SolidBrush(Theme.Good))
                            g.DrawString("(推荐)", Theme.FSmall, b, bx, cy + 1);
                    }
                }
                if (Data.ShowAi)
                {
                    Theme.DrawStars(g, starX, cy, st);
                    float stX = starX + starCell * 5f + 3;
                    using (var b = new SolidBrush(Theme.Dim))
                        g.DrawString(stTxt, Theme.FSmall, b, stX, cy + 1);
                }

                cy += 22;

                int evSum = 0; foreach (var v in m.Ev) evSum += v;
                string head = "努力值 " + evSum + "/510";
                g.DrawString(head, Theme.FSmall, brDim, card.X + 10, cy);
                float ex = card.X + 10 + g.MeasureString(head, Theme.FSmall).Width + 10;
                for (int i = 0; i < 6; i++)
                {
                    string seg = Data.StatShort[i] + " " + m.Ev[i];
                    using (var b = new SolidBrush(Theme.StatColor(Data.StatName[i])))
                        g.DrawString(seg, Theme.FSmall, b, ex, cy);
                    ex += g.MeasureString(seg, Theme.FSmall).Width + 10;
                }
                cy += 19;

                g.DrawString(ivTxt, Theme.FSmall, brDim, card.X + 10, cy);
                // fixed column so 种族值 lines up across cards regardless of IV digit widths
                float bsX = wrap ? card.X + 10 : Math.Max(card.X + 292, card.X + 34 + w1);
                float bsY = wrap ? cy + 17 : cy;
                g.DrawString(bsTxt, Theme.FSmall, brDim, bsX, bsY);
                int bsSum = 0; for (int k = 0; k < bs.Length; k++) bsSum += bs[k];
                g.DrawString("(总值 " + bsSum + ")", Theme.FSmall, brDim,
                    bsX + g.MeasureString(bsTxt, Theme.FSmall).Width + 6, bsY);

                y += cardH + 8;
            }
        }
        g.Restore(stc);
        if (AutoScrollMinSize.Height != y + 6) AutoScrollMinSize = new Size(0, y + 6);
    }

    static string StatBlock(string[] labels, int[] vals)
    {
        var sb = new System.Text.StringBuilder();
        for (int i = 0; i < 6 && i < vals.Length; i++)
        {
            if (i > 0) sb.Append(" ");
            sb.Append(labels[i]).Append(vals[i].ToString().PadLeft(3));
        }
        return sb.ToString();
    }
}

class EnemyForm : Form
{
    public EnemyForm()
    {
        FormBorderStyle = FormBorderStyle.None;
        this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.None;
        TopMost = true;
        ShowInTaskbar = false;
        BackColor = Theme.Bg;
        Width = 750; Height = 240;
        StartPosition = FormStartPosition.Manual;
        Location = new Point(Screen.PrimaryScreen.WorkingArea.Right - 640, 120);
        DoubleBuffered = true;
    }
    public int Slot;
    public Action Moved;
    Rectangle btnDetail = Rectangle.Empty;

    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern bool ReleaseCapture();
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, IntPtr l);

    protected override void OnMouseDown(MouseEventArgs e)
    {
        base.OnMouseDown(e);
        if (btnDetail.Contains(e.Location))
        {
            var en = Slot == 0 ? Bridge.ViewEnemy() : Bridge.Enemy2;
            if (en != null)
            {
                if (DexDetailForm.Current != null && !DexDetailForm.Current.IsDisposed)
                {
                    DexDetailForm.Current.SetCode(en.Code);
                    DexDetailForm.Current.Activate();
                }
                else
                {
                    var f = new DexDetailForm(en.Code);
                    DexDetailForm.Current = f;
                    f.StartPosition = FormStartPosition.Manual;
                    var cp = Cursor.Position;
                    f.Location = new Point(cp.X - f.Width - 12, cp.Y - 24);
                    f.Show();
                }
            }
            return;
        }
        // clicking the opposing team list selects a Pokémon instead of dragging the window
        if (Slot == 0 && Bridge.EnemyParty.Count > 1)
        {
            int listW = 172;
            int cardH = Height - 44;
            int lx = Width - 8 - listW;
            if (e.X >= lx && e.X <= lx + listW - 6 && e.Y >= 36 && e.Y < 36 + cardH)
            {
                int idx = (e.Y - 36 - 20) / 26;
                Bridge.EnemySelectManual = true;
                if (idx >= 0 && idx < Bridge.EnemyParty.Count) Bridge.EnemySelect = idx;
                Invalidate();
                return;
            }
        }
        ReleaseCapture();
        SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero);
    }

    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x84)   // WM_NCHITTEST: normal client handling over the buttons
        {
            long lp = m.LParam.ToInt64();
            int sx = (short)(lp & 0xFFFF), sy = (short)((lp >> 16) & 0xFFFF);
            var cp = PointToClient(new Point(sx, sy));
            bool client = btnDetail.Contains(cp);
            if (!client && Slot == 0 && Bridge.EnemyParty.Count > 1)
            {
                int listW = 172, cardH = Height - 44, lx = Width - 8 - listW;
                if (cp.X >= lx && cp.X <= lx + listW - 6 && cp.Y >= 36 && cp.Y < 36 + cardH) client = true;
            }
            if (client) { m.Result = (IntPtr)1; return; }
        }
        base.WndProc(ref m);
        if (m.Msg == 0x84 && (int)m.Result == 1) m.Result = (IntPtr)2;
        if (m.Msg == 0x232 && Moved != null) Moved();
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.Clear(Theme.Bg);

        using (var br = new SolidBrush(Theme.Panel)) g.FillRectangle(br, 0, 0, Width, 30);
        using (var br = new SolidBrush(Theme.Line)) g.FillRectangle(br, 0, 29, Width, 1);

        var en = Slot == 0 ? Bridge.ViewEnemy() : Bridge.Enemy2;
        if (en == null)
        {
            using (var b = new SolidBrush(Color.FromArgb(255, 235, 222)))
                g.DrawString("当前无对战", Theme.FTitle, b, 12, 6);
            Height = 44;
            return;
        }

        using (var b = new SolidBrush(Color.FromArgb(255, 235, 222)))
            g.DrawString("对手", Theme.FTitle, b, 12, 5);
        using (var b = new SolidBrush(en.Shiny ? Color.FromArgb(255, 214, 90) : Color.White))
            g.DrawString(Data.MonName(en.Code) + "  Lv" + en.Level, Theme.FName, b, 50, 4);
        if (en.Shiny)
        {
            float nwx = 50 + g.MeasureString(Data.MonName(en.Code) + "  Lv" + en.Level, Theme.FName).Width + 6;
            string tag0 = "闪光";
            var sz0 = g.MeasureString(tag0, Theme.FChip);
            var rect0 = new Rectangle((int)nwx, 4, (int)sz0.Width + 10, 16);
            Theme.FillRound(g, Color.FromArgb(238, 178, 48), rect0, 6);
            using (var bb = new SolidBrush(Color.FromArgb(90, 30, 10)))
                g.DrawString(tag0, Theme.FChip, bb, rect0.X + 5, rect0.Y + 1);
        }
        {
            var track = new Rectangle(Width - 132, 10, 90, 9);
            Theme.FillRound(g, Color.FromArgb(120, 40, 26), track, 4);
            int w = en.MaxHp > 0 ? Math.Max(0, Math.Min(90, en.Hp * 90 / en.MaxHp)) : 0;
            if (w > 0) Theme.FillRound(g, Theme.HpColor(en.Hp, en.MaxHp), new Rectangle(Width - 132, 10, w, 9), 4);
            using (var b = new SolidBrush(Color.White))
                g.DrawString(en.Hp + "/" + en.MaxHp, Theme.FSmall, b, Width - 36, 7);
            using (var b = new SolidBrush(Color.FromArgb(255, 235, 222)))
                g.DrawString("HP", Theme.FSmall, b, Width - 156, 7);
        }
        {
            btnDetail = new Rectangle(Width - 236, 6, 60, 20);
            Theme.FillRound(g, Theme.Panel, btnDetail, 6);
            using (var sf2 = new StringFormat())
            using (var bw = new SolidBrush(Color.White))
            {
                sf2.Alignment = StringAlignment.Center;
                sf2.LineAlignment = StringAlignment.Center;
                g.DrawString("详细", Theme.FSmall, bw, btnDetail, sf2);
            }
        }

        var actives = new List<Mon>();
        var activeIdx = new List<int>();
        int ia = Bridge.PlayerSlotA >= 0 && Bridge.PlayerSlotA < Bridge.Party.Count ? Bridge.PlayerSlotA : 0;
        if (Bridge.Party.Count > 0) { actives.Add(Bridge.Party[ia]); activeIdx.Add(ia); }
        int ib = Bridge.PlayerSlotB;
        if (ib >= 0 && ib < Bridge.Party.Count && ib != ia && Bridge.Party[ib].Hp > 0)
        {
            actives.Add(Bridge.Party[ib]);
            activeIdx.Add(ib);
        }
        int moveCount = 0;
        foreach (var am in actives)
            foreach (var mid in am.Moves4) if (mid != 0) moveCount++;
        int cardH = 106 + moveCount * 17 + (actives.Count - 1) * 20;
        int listW = (Slot == 0 && Bridge.EnemyParty.Count > 1) ? 172 : 0;
        int listNeed = 20 + Math.Min(6, Bridge.EnemyParty.Count) * 26 + 10;
        int wantH = 36 + Math.Max(cardH, listNeed) + 10;
        if (Height != wantH) Height = wantH;
        var card = new Rectangle(8, 36, Width - 16 - listW, cardH);
        Theme.FillRound(g, Theme.Card, card, 10);
        Theme.StrokeRound(g, Theme.Line, card, 10, 1.4f);

        int cy = card.Y + 6;
        using (var brText = new SolidBrush(Theme.Text))
        using (var brDim = new SolidBrush(Theme.Dim))
        {
            float tx = card.X + 10;
            foreach (var tp in Data.TypeOf(en.Code).Split('/'))
                tx += Theme.TypeChip(g, tp, tx, cy) + 4;
            var natE = Data.Natures[((en.Nature % 25) + 25) % 25];
            string natE2 = (natE[1] == "" && natE[2] == "") ? natE[0] : natE[0] + "(+" + natE[1] + " −" + natE[2] + ")";
            string abilTxt2 = "特性 " + Data.AbilName(en.Code, en.AbilSlot) + "  性格 " + natE2;
            float abilX2 = tx + 6;
            float starX2 = card.Right - 96;
            g.DrawString(abilTxt2, Theme.FSmall, brDim, abilX2, cy + 1);
            if (Data.ShowAi && Data.IsRecommended(en))
            {
                float bx2 = abilX2 + g.MeasureString(abilTxt2, Theme.FSmall).Width - 1f;
                using (var b = new SolidBrush(Theme.Good))
                    g.DrawString("(推荐)", Theme.FSmall, b, bx2, cy + 1);
            }
            if (Data.ShowAi)
            {
                int score2 = Data.ScoreMon(en);
                double st2 = Math.Max(0.5, Math.Min(5.0, score2 / 20.0 + Data.BuildBonus(en.Code)));
                float sw2 = Theme.DrawStars(g, starX2, cy, st2);
                string stTxt2 = "(" + st2.ToString("0.0") + ")";
                using (var b = new SolidBrush(Theme.Dim))
                    g.DrawString(stTxt2, Theme.FSmall, b, starX2 + sw2 + 3, cy + 1);
            }

            cy += 21;

            string weak = "", resist = "";
            string mine = Data.TypeOf(en.Code);
            if (mine != "?")
            {
                var w = new List<string>(); var r2 = new List<string>();
                foreach (var an in Data.TypeNames)
                {
                    double ef = Data.Eff(an, mine);
                    if (ef > 1) w.Add(an);
                    else if (ef < 1) r2.Add(an);
                }
                weak = string.Join("/", w.ToArray());
                resist = string.Join("/", r2.ToArray());
            }
            g.DrawString("弱点 " + (weak.Length > 0 ? weak : "无"), Theme.FSmall, brText, card.X + 10, cy);
            g.DrawString("抵抗 " + (resist.Length > 0 ? resist : "无"), Theme.FSmall, brDim, card.X + 190, cy);
            cy += 19;

            string dl = Data.DropLabel(en.Code);
            string dropTxt2 = "掉落 " + (dl.Length > 0 ? dl : "无");
            using (var b = new SolidBrush(Color.FromArgb(176, 96, 20)))
            {
                if (Data.ShowEnemyItem)
                {
                {
                    float lw2 = g.MeasureString("携带 ", Theme.FSmall).Width;
                    g.DrawString("携带 ", Theme.FSmall, brDim, card.X + 10, cy);
                    using (var bi = new SolidBrush(Theme.ItemName))
                        g.DrawString(Data.ItemLabel(en.Item), Theme.FSmall, bi, card.X + 10 + lw2, cy);
                }
                    g.DrawString(dropTxt2, Theme.FSmall, b, card.X + 190, cy);
                }
                else
                {
                    g.DrawString(dropTxt2, Theme.FSmall, b, card.X + 10, cy);
                }
            }
            cy += 19;

            g.DrawString("击败可得 ", Theme.FSmall, brDim, card.X + 10, cy);
            float ex = card.X + 10 + g.MeasureString("击败可得 ", Theme.FSmall).Width;
            var parts = Data.EvYieldOf(en.Code).Split('、');
            for (int i = 0; i < parts.Length; i++)
            {
                string seg = parts[i] + (i < parts.Length - 1 ? "、" : "");
                using (var b = new SolidBrush(Theme.StatColor(parts[i])))
                    g.DrawString(seg, Theme.FSmall, b, ex, cy);
                ex += g.MeasureString(seg, Theme.FSmall).Width;
            }
            cy += 20;

            for (int ai = 0; ai < actives.Count; ai++)
            {
                if (moveCount == 0) break;
                var atkMon = actives[ai];
                using (var pen = new Pen(Theme.Line)) g.DrawLine(pen, card.X + 8, cy, card.Right - 8, cy);
                cy += 4;
                string who = (activeIdx[ai] + 1) + "号位 ";
                g.DrawString(who + Data.MonName(atkMon.Code) + " 的招式", Theme.FSmall, brDim, card.X + 10, cy);
                cy += 16;
                for (int mi2 = 0; mi2 < atkMon.Moves4.Length; mi2++)
                {
                    int mid = atkMon.Moves4[mi2];
                    if (mid == 0) continue;
                    string nm = Data.Moves.ContainsKey(mid) ? Data.Moves[mid][0] : ("#" + mid);
                    string cls = Data.Moves.ContainsKey(mid) ? Data.Moves[mid][3] : "?";
                    string tp = Data.Moves.ContainsKey(mid) ? Data.Moves[mid][2] : "?";
                    float mx = card.X + 12;
                    mx += Theme.TypeChip(g, tp, mx, cy) + 4;
                    g.DrawString(nm, Theme.FSmall, brText, mx + 4, cy - 1);
                    mx += 4 + g.MeasureString(nm, Theme.FSmall).Width + 6;
                    int rem = mi2 < atkMon.Pp4.Length ? atkMon.Pp4[mi2] : -1;
                    int mxp = Data.MaxPP(mid, (atkMon.PpBonus >> (mi2 * 2)) & 3);
                    if (rem >= 0)
                    {
                        using (var bpp = new SolidBrush(Theme.PpColor(rem, mxp < 0 ? rem : mxp)))
                            g.DrawString(mxp >= 0 ? "PP" + rem + "/" + mxp : "PP" + rem, Theme.FSmall, bpp, mx, cy - 1);
                    }
                    if (Data.Moves.ContainsKey(mid) && cls != "变")
                    {
                        int power = int.Parse(Data.Moves[mid][1]);
                        double fixedPct = Data.FixedDmgPct(mid, atkMon.Level, en.MaxHp, en.Hp);
                        double eff = Data.Eff(tp, Data.TypeOf(en.Code));
                        if (fixedPct >= 0)
                        {
                            // fixed damage ignores stats, STAB and type effectiveness
                            g.DrawString(string.Format("{0:0}%", fixedPct), Theme.FSmall, brDim, card.Right - 130, cy - 1);
                            using (var b = new SolidBrush(Theme.Dim))
                                g.DrawString("固定", Theme.FSmall, b, card.Right - 52, cy - 1);
                        }
                        else if (power <= 1)
                        {
                            g.DrawString(Data.OhkoMoves.Contains(mid) ? "必杀" : "变动", Theme.FSmall, brDim, card.Right - 130, cy - 1);
                            if (!Data.OhkoMoves.Contains(mid))
                                using (var b = new SolidBrush(eff >= 2 ? Theme.Good : (eff <= 0.5 ? Theme.Bad : Theme.Dim)))
                                    g.DrawString(Bridge.MultText(eff), Theme.FSmall, b, card.Right - 52, cy - 1);
                        }
                        else
                        {
                            var atk = atkMon;
                            int A = cls == "物" ? atk.Atk : atk.Spa;
                            int Dd = cls == "物" ? en.Def : en.Spd;
                            if (A <= 0) A = 1; if (Dd <= 0) Dd = 1;
                            double baseD = (((2.0 * atk.Level / 5.0 + 2.0) * power * A / Dd) / 50.0) + 2.0;
                            double stab = 1.0;
                            foreach (var t in Data.TypeOf(atk.Code).Split('/')) if (t == tp) stab = 1.5;
                            double pct = baseD * stab * eff * 0.925 / Math.Max(1, en.MaxHp) * 100.0;
                            g.DrawString(string.Format("{0:0}%~{1:0}%", pct * 0.85, pct), Theme.FSmall, brDim, card.Right - 130, cy - 1);
                            using (var b = new SolidBrush(eff >= 2 ? Theme.Good : (eff <= 0.5 ? Theme.Bad : Theme.Dim)))
                                g.DrawString(Bridge.MultText(eff), Theme.FSmall, b, card.Right - 52, cy - 1);
                        }
                    }
                    else g.DrawString("变化", Theme.FSmall, brDim, card.Right - 130, cy - 1);
                    cy += 17;
                }
            }
        }

        // opposing team list on the right; click a row to inspect that Pokémon
        int listBottom = card.Bottom;
        if (listW > 0)
        {
            int lx = card.Right + 6, ly = card.Y;
            int lh = 20 + Math.Min(6, Bridge.EnemyParty.Count) * 26 + 8;
            listBottom = ly + lh;
            var panel = new Rectangle(lx, ly, listW - 6, lh);
            Theme.FillRound(g, Theme.Card, panel, 8);
            Theme.StrokeRound(g, Theme.Line, panel, 8, 1.2f);
            using (var bd = new SolidBrush(Theme.Dim))
                g.DrawString("对方队伍", Theme.FSmall, bd, lx + 8, ly + 4);
            for (int i = 0; i < Bridge.EnemyParty.Count && i < 6; i++)
            {
                var eo = Bridge.EnemyParty[i];
                int ry = ly + 20 + i * 26;
                if (ry + 24 > panel.Bottom) break;
                bool sel = i == Bridge.EnemySelect;
                var row = new Rectangle(lx + 4, ry, panel.Width - 8, 24);
                if (sel) Theme.FillRound(g, Color.FromArgb(226, 214, 190), row, 6);
                using (var bn = new SolidBrush(sel ? Theme.Text : Theme.Dim))
                    g.DrawString(Data.MonName(eo.Code), Theme.FSmall, bn, row.X + 6, row.Y + 2);
                float tpx = row.X + 52;
                float tlimit = row.Right - 52;
                foreach (var tpn in Data.TypeOf(eo.Code).Split('/'))
                {
                    float twd = g.MeasureString(tpn, Theme.FSmall).Width;
                    if (tpx + twd > tlimit) break;
                    using (var bt = new SolidBrush(Theme.TypeColor(tpn)))
                        g.DrawString(tpn, Theme.FSmall, bt, tpx, row.Y + 2);
                    tpx += twd + 1;
                }
                using (var bl = new SolidBrush(Theme.Dim))
                    g.DrawString("Lv" + eo.Level, Theme.FSmall, bl, row.X + 6, row.Y + 12);
                int hw = 44;
                var hb = new Rectangle(row.Right - hw - 6, row.Y + 12, hw, 6);
                Theme.FillRound(g, Color.FromArgb(224, 216, 198), hb, 3);
                int fw = eo.MaxHp > 0 ? Math.Max(0, Math.Min(hw, eo.Hp * hw / eo.MaxHp)) : 0;
                if (fw > 1) Theme.FillRound(g, Theme.HpColor(eo.Hp, eo.MaxHp), new Rectangle(hb.X, hb.Y, fw, hb.Height), 3);
            }
        }

        Height = Math.Max(card.Bottom, listBottom) + 8;
    }
}


class DexDetailForm : Form
{
    public static DexDetailForm Current;

    int code;
    readonly Panel page1 = new Panel(), page2 = new Panel(), page3 = new Panel();
    readonly Panel head = new Panel();
    readonly ListView moves = new ListView();
    int tab;
    readonly List<Rectangle> linkRects = new List<Rectangle>();
    readonly List<int> linkCodes = new List<int>();

    static readonly string[] TabTitles = { "基础信息", "升级技能", "招式推荐" };
    int TabCount
    {
        get
        {
            System.Collections.Generic.List<Data.BuildInfo> bl;
            return Data.Builds.TryGetValue(code, out bl) && bl.Count > 0 ? 3 : 2;
        }
    }

    Rectangle TabRect(int i) { return new Rectangle(12 + i * 96, 6, 88, 30); }

    public DexDetailForm(int c)
    {
        code = c;
        Width = 560; Height = 540;
        StartPosition = FormStartPosition.CenterParent;
        BackColor = Theme.Bg;
        FormBorderStyle = FormBorderStyle.FixedToolWindow;
        MaximizeBox = false; MinimizeBox = false;
        TopMost = true;
        DoubleBuffered = true; KeyPreview = true;
        KeyDown += (s2, e2) => { if (e2.KeyCode == Keys.Escape) Close(); };
        FormClosed += (s2, e2) => { if (Current == this) Current = null; };

        head.Dock = DockStyle.Top; head.Height = 42; head.BackColor = Theme.Panel;
        head.Paint += (s2, e2) => PaintTabs(e2.Graphics);
        head.MouseDown += (s2, e2) =>
        {
            for (int i = 0; i < TabCount; i++)
                if (TabRect(i).Contains(e2.Location)) { tab = i; Switch(); return; }
        };

        foreach (var pg in new[] { page1, page2, page3 })
        {
            pg.Dock = DockStyle.Fill;
            pg.BackColor = Theme.Bg;
            pg.Visible = false;
        }

        page1.Paint += (s2, e2) => PaintInfo(e2.Graphics);
        page1.MouseMove += (s2, e2) =>
        {
            bool on = false;
            foreach (var r in linkRects) if (r.Contains(e2.Location)) { on = true; break; }
            page1.Cursor = on ? Cursors.Hand : Cursors.Default;
        };
        page1.MouseDown += (s2, e2) =>
        {
            for (int i = 0; i < linkRects.Count; i++)
                if (linkRects[i].Contains(e2.Location) && i < linkCodes.Count && linkCodes[i] != code)
                {
                    SetCode(linkCodes[i]);
                    return;
                }
        };

        moves.Dock = DockStyle.Fill;
        moves.View = View.Details; moves.FullRowSelect = true;
        moves.BackColor = Theme.Card; moves.ForeColor = Theme.Text;
        moves.BorderStyle = BorderStyle.None; moves.Font = Theme.FSmall;
        moves.Columns.Add("等级", 60); moves.Columns.Add("招式", 170);
        moves.Columns.Add("属性", 70); moves.Columns.Add("威力", 60); moves.Columns.Add("分类", 60);
        page2.Controls.Add(moves);

        page3.Paint += (s2, e2) => PaintBuilds(e2.Graphics);

        Controls.Add(page1); Controls.Add(page2); Controls.Add(page3); Controls.Add(head);
        page1.Visible = true;
        Switch();
        SetCode(c);
    }

    public void SetCode(int c)
    {
        code = c;
        Text = Data.MonName(c);
        int tc = TabCount;
        if (tab >= tc) tab = tc - 1;
        FillMoves();
        Switch();
        page1.Invalidate();
        page3.Invalidate();
    }

    void FillMoves()
    {
        moves.BeginUpdate();
        moves.Items.Clear();
        int[] pairs;
        if (Data.LearnPairs.TryGetValue(code, out pairs))
        {
            var ordered = new List<int[]>();
            foreach (var v in pairs) ordered.Add(new[] { v >> 16, v & 0xFFFF });
            ordered.Sort((a, b) => a[0].CompareTo(b[0]));
            foreach (var e in ordered)
            {
                string[] mv;
                string nm = "#" + e[1], tp = "?", pw = "-", cl = "-";
                if (Data.Moves.TryGetValue(e[1], out mv))
                {
                    nm = mv[0]; tp = mv[2]; pw = mv[1]; cl = mv[3];
                    if (cl == "变") pw = "-";
                }
                moves.Items.Add(new ListViewItem(new[] { "Lv" + e[0], nm, tp, pw, cl }));
            }
        }
        moves.EndUpdate();
    }

    void PaintTabs(Graphics g)
    {
        for (int i = 0; i < TabCount; i++)
        {
            var r = TabRect(i);
            bool on = i == tab;
            using (var sf = new StringFormat())
            using (var b = new SolidBrush(on ? Color.FromArgb(255, 246, 234) : Color.FromArgb(255, 214, 200)))
            {
                sf.Alignment = StringAlignment.Center;
                sf.LineAlignment = StringAlignment.Center;
                g.DrawString(TabTitles[i], Theme.FTitle, b, r, sf);
            }
            if (on)
                using (var b = new SolidBrush(Color.FromArgb(255, 246, 234)))
                    g.FillRectangle(b, r.X + 14, 36, r.Width - 28, 3);
        }
        using (var b = new SolidBrush(Color.FromArgb(146, 46, 28))) g.FillRectangle(b, 0, 41, head.Width, 1);
    }

    void PaintInfo(Graphics g)
    {
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.Clear(Theme.Bg);
        linkRects.Clear(); linkCodes.Clear();
        using (var text = new SolidBrush(Theme.Text))
        using (var dim = new SolidBrush(Theme.Dim))
        using (var link = new SolidBrush(Theme.ItemName))
        {
            int y = 12, lx = 18, vx = 92;
            g.DrawString("名称", Theme.FSmall, dim, lx, y);
            g.DrawString(Data.MonName(code), Theme.FName, text, vx, y - 2);
            y += 26;
            g.DrawString("属性", Theme.FSmall, dim, lx, y);
            g.DrawString(Data.TypeOf(code), Theme.FSmall, text, vx, y);
            y += 24;
            string a0 = Data.AbilName(code, 0), a1 = Data.AbilName(code, 1);
            g.DrawString("特性", Theme.FSmall, dim, lx, y);
            string ab = a0 + (a1.Length > 0 && a1 != a0 ? " / " + a1 : "");
            g.DrawString(ab, Theme.FSmall, text, vx, y);
            y += 20;
            for (int ai = 0; ai < 2; ai++)
            {
                if (ai == 1 && a1 == a0) break;          // same ability twice
                string an = ai == 0 ? a0 : a1;
                if (an.Length == 0) continue;
                string desc;
                string line = (a1.Length > 0 && a1 != a0 ? an + "：" : "") + (Data.AbilDesc.TryGetValue(an, out desc) ? desc : "");
                float limit2 = page1.Width - vx - 12;
                string rest2 = line;
                int line2 = 0;
                while (rest2.Length > 0 && line2 < 3)
                {
                    int take2 = rest2.Length;
                    while (take2 > 1 && g.MeasureString(rest2.Substring(0, take2), Theme.FSmall).Width > limit2) take2--;
                    g.DrawString(rest2.Substring(0, take2), Theme.FSmall, dim, vx, y + line2 * 17);
                    rest2 = rest2.Substring(take2);
                    line2++;
                }
                y += 17 * line2 + 2;
            }
            y += 8;

            // evolution tree: walk to the base form, then follow single-child steps
            g.DrawString("进化", Theme.FSmall, dim, lx, y);
            int root = code;
            for (int guard = 0; guard < 6; guard++)
            {
                int pv = -1;
                foreach (var kv in Data.Evo)
                    foreach (var e in kv.Value)
                        if (e[2] == root) pv = kv.Key;
                if (pv < 0) break;
                root = pv;
            }
            var spine = new List<int>();
            var spineLbl = new List<string>();
            spine.Add(root);
            spineLbl.Add("");
            int cur2 = root;
            for (int st = 0; st < 4; st++)
            {
                List<int[]> nx2;
                if (!Data.Evo.TryGetValue(cur2, out nx2) || nx2.Count != 1) break;
                spine.Add(nx2[0][2]);
                spineLbl.Add(Data.EvoLabel(nx2[0][0], nx2[0][1]));
                cur2 = nx2[0][2];
            }
            float bx = vx, by = y - 4;
            const int bw = 96, bh = 52;
            float lastBoxX = bx;
            for (int st = 0; st < spine.Count; st++)
            {
                if (st > 0)
                {
                    g.DrawString(spineLbl[st], Theme.FSmall, dim, bx, by + 2);
                    bx += 32;
                    g.DrawString("→", Theme.FName, dim, bx - 6, by + 14);
                    bx += 20;
                }
                DrawEvoBox(g, bx, by, bw, bh, spine[st], text, dim);
                if (spine[st] != code)
                {
                    linkRects.Add(new Rectangle((int)bx, (int)by, bw, bh));
                    linkCodes.Add(spine[st]);
                }
                lastBoxX = bx;
                bx += bw + 4;
            }
            float evoH = bh;
            List<int[]> br;
            if (Data.Evo.TryGetValue(cur2, out br) && br.Count > 1)
            {
                float ax = lastBoxX + bw + 10;
                int cols = br.Count > 3 ? 2 : 1;
                int rows = (br.Count + cols - 1) / cols;
                for (int bi = 0; bi < br.Count; bi++)
                {
                    int col = bi % cols, row = bi / cols;
                    float cx = ax + (cols == 1 ? 22 : col * (bw + 40));
                    float ry = by + row * (bh + 34);
                    string lbl = Data.EvoLabel(br[bi][0], br[bi][1]);
                    g.DrawString(lbl, Theme.FSmall, dim, cx + 2, ry - 14);
                    if (cols == 1) g.DrawString("→", Theme.FName, dim, cx - 22, ry + 12);
                    DrawEvoBox(g, cx, ry, bw, bh, br[bi][2], text, dim);
                    if (br[bi][2] != code)
                    {
                        linkRects.Add(new Rectangle((int)cx, (int)ry, bw, bh));
                        linkCodes.Add(br[bi][2]);
                    }
                }
                evoH = (rows - 1) * (bh + 34) + bh;
            }
            y += (int)(evoH + 16);

            int[] bsNow;
            Data.BaseStats.TryGetValue(code, out bsNow);
            g.DrawString("种族值", Theme.FSmall, dim, lx, y);
            var names = new[] { "HP", "物攻", "物防", "速度", "特攻", "特防" };
            if (bsNow != null && bsNow.Length >= 6)
            {
                int tot2 = 0;
                for (int i = 0; i < names.Length; i++)
                {
                    int col = i % 3, row = i / 3;
                    float sx = vx + col * 130, sy = y + row * 22;
                    g.DrawString(names[i], Theme.FSmall, dim, sx, sy);
                    g.DrawString(bsNow[i].ToString(), Theme.FSmall, text, sx + 40, sy);
                    tot2 += bsNow[i];
                }
                g.DrawString("总和", Theme.FSmall, dim, vx, y + 44);
                g.DrawString(tot2.ToString(), Theme.FSmall, text, vx + 40, y + 44);
            }
            y += 76;

            string locs = "";
            foreach (var row in Data.Dex)
            {
                int rc = -1;
                if (row.Length >= 9) int.TryParse(row[8], out rc);
                if (rc == code && row.Length > 4) { locs = row[4]; break; }
            }
            g.DrawString("出现地点", Theme.FSmall, dim, lx, y);
            if (locs.Length == 0) g.DrawString("暂无", Theme.FSmall, dim, vx, y);
            else
            {
                float limit = page1.Width - vx - 16;
                string rest = locs;
                int line = 0;
                while (rest.Length > 0 && line < 4)
                {
                    int take = rest.Length;
                    while (take > 1 && g.MeasureString(rest.Substring(0, take), Theme.FSmall).Width > limit) take--;
                    g.DrawString(rest.Substring(0, take), Theme.FSmall, text, vx, y + line * 18);
                    rest = rest.Substring(take);
                    line++;
                }
            }
        }
    }

    void DrawEvoBox(Graphics g, float x, float y, int w, int h, int c, Brush text, Brush dim)
    {
        var r = new Rectangle((int)x, (int)y, w, h);
        bool self = c == code;
        Theme.FillRound(g, self ? Color.FromArgb(238, 226, 200) : Theme.Card, r, 8);
        Theme.StrokeRound(g, self ? Color.FromArgb(200, 150, 60) : Theme.Line, r, 8, self ? 1.8f : 1.2f);
        string nm = Data.MonName(c);
        using (var sf = new StringFormat())
        {
            sf.Alignment = StringAlignment.Center;
            sf.LineAlignment = StringAlignment.Center;
            g.DrawString(nm, Theme.FSmall, self ? text : dim, r, sf);
        }
    }

    void PaintBuilds(Graphics g)
    {
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.Clear(Theme.Bg);
        using (var text = new SolidBrush(Theme.Text))
        using (var dim = new SolidBrush(Theme.Dim))
        {
            System.Collections.Generic.List<Data.BuildInfo> bl;
            int y = 12;
            if (!Data.Builds.TryGetValue(code, out bl) || bl.Count == 0)
            {
                g.DrawString("暂无推荐配置", Theme.FSmall, dim, 18, y);
                return;
            }
            int idx = 1;
            foreach (var bi in bl)
            {
                int h = 104;
                var card = new Rectangle(12, y, page3.Width - 24, h);
                Theme.FillRound(g, Theme.Card, card, 10);
                Theme.StrokeRound(g, Theme.Line, card, 10, 1.2f);
                g.DrawString("配置 " + idx++, Theme.FName, text, card.X + 14, card.Y + 4);
                int cy = card.Y + 26;
                g.DrawString("特性", Theme.FSmall, dim, card.X + 18, cy);
                g.DrawString(bi.Ability.Length > 0 ? bi.Ability : "-", Theme.FSmall, text, card.X + 66, cy);
                cy += 18;
                g.DrawString("性格", Theme.FSmall, dim, card.X + 18, cy);
                g.DrawString(bi.Nature.Length > 0 ? bi.Nature : "-", Theme.FSmall, text, card.X + 66, cy);
                cy += 18;
                g.DrawString("努力", Theme.FSmall, dim, card.X + 18, cy);
                g.DrawString(bi.Ev.Length > 0 ? bi.Ev : "-", Theme.FSmall, text, card.X + 66, cy);
                cy += 18;
                g.DrawString("招式", Theme.FSmall, dim, card.X + 18, cy);
                float mx = card.X + 66;
                foreach (var mid in bi.Moves)
                {
                    string[] mv;
                    string nm = "#" + mid;
                    if (Data.Moves.TryGetValue(mid, out mv)) nm = mv[0];
                    g.DrawString(nm, Theme.FSmall, text, mx, cy);
                    mx += g.MeasureString(nm, Theme.FSmall).Width + 14;
                }
                y += h + 8;
            }
            g.DrawString("（自动提取，仅供参考）", Theme.FSmall, dim, 16, y + 2);
        }
    }

    void Switch()
    {
        page1.Visible = tab == 0;
        page2.Visible = tab == 1;
        page3.Visible = tab == 2;
        if (tab == 0) page1.BringToFront();
        if (tab == 1) page2.BringToFront();
        if (tab == 2) page3.BringToFront();
        head.Invalidate();
    }
}

class BoxPanel : PageBase
{
    public int SelectedBox;
    public BoxPanel() { AutoScroll = true; }

    Rectangle ChipRect(int i)
    {
        int col = i % 7, row = i / 7;
        return new Rectangle(14 + col * 98, 70 + row * 32, 92, 27);
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.Clear(Theme.Bg);
        PaintHeader(g);
        var st = g.Save();
        g.SetClip(new Rectangle(0, 60, Width, Math.Max(0, Height - 60)));
        g.TranslateTransform(0, AutoScrollPosition.Y);

        for (int i = 0; i < 14; i++)
        {
            var r = ChipRect(i);
            bool on = i == SelectedBox;
            Theme.FillRound(g, on ? Theme.Panel : Theme.Card, r, 7);
            Theme.StrokeRound(g, Theme.Line, r, 7, 1.2f);
            using (var sf = new StringFormat())
            using (var b = new SolidBrush(on ? Color.White : Theme.Text))
            {
                sf.Alignment = StringAlignment.Center;
                sf.LineAlignment = StringAlignment.Center;
                g.DrawString("盒子" + (i + 1), Theme.FSmall, b, r, sf);
            }
        }

        int y = 70 + 2 * 32 + 22;
        var list = Bridge.BoxMons[SelectedBox];
        using (var brText = new SolidBrush(Theme.Text))
        using (var brDim = new SolidBrush(Theme.Dim))
        {
            if (list == null || list.Count == 0)
            {
                int total = 0;
                for (int bi = 0; bi < 14; bi++) if (Bridge.BoxMons[bi] != null) total += Bridge.BoxMons[bi].Count;
                g.DrawString(total == 0 ? "还没有盒子数据（进一次盒子界面即可）" : "这个盒子还没有宝可梦", Theme.FSmall, brDim, 18, y);
                g.Restore(st);
                if (AutoScrollMinSize.Height != y + 30) AutoScrollMinSize = new Size(0, y + 30);
                return;
            }
            foreach (var m in list)
            {
                var row = new Rectangle(14, y, Width - 40 - ScrollPad, 30);
                Theme.FillRound(g, Theme.Card, row, 8);
                Theme.StrokeRound(g, Theme.Line, row, 8, 1.2f);
                float tx = row.X + 8;
                g.DrawString("第" + (m.Slot + 1) + "格", Theme.FSmall, brDim, tx, row.Y + 8);
                tx += 44;
                string nm = Data.MonName(m.Code);
                g.DrawString(nm, Theme.FName, brText, tx, row.Y + 3);
                tx += g.MeasureString(nm, Theme.FName).Width + 8;
                foreach (var tp in Data.TypeOf(m.Code).Split('/'))
                    tx += Theme.TypeChip(g, tp, tx, row.Y + 7) + 4;
                g.DrawString("Lv" + m.Level, Theme.FSmall, brText, tx + 4, row.Y + 7);
                tx += 42;

                var nat = Data.Natures[((m.Nature % 25) + 25) % 25];
                string natTxt = (nat[1] == "" && nat[2] == "") ? nat[0] : nat[0] + "+" + nat[1] + "−" + nat[2];
                g.DrawString(natTxt, Theme.FSmall, brDim, tx, row.Y + 7);
                tx += g.MeasureString(natTxt, Theme.FSmall).Width + 10;

                string abTxt = "特性 " + Data.AbilName(m.Code, m.AbilSlot);
                g.DrawString(abTxt, Theme.FSmall, brDim, tx, row.Y + 7);
                tx += g.MeasureString(abTxt, Theme.FSmall).Width;
                if (Data.IsRecommended(m))
                {
                    using (var bg = new SolidBrush(Theme.Good))
                        g.DrawString("(推荐)", Theme.FSmall, bg, tx - 1, row.Y + 7);
                    tx += g.MeasureString("(推荐)", Theme.FSmall).Width - 1;
                }
                tx += 10;

                float iw = g.MeasureString("携带 ", Theme.FSmall).Width;
                g.DrawString("携带 ", Theme.FSmall, brDim, tx, row.Y + 7);
                using (var bi = new SolidBrush(Theme.ItemName))
                    g.DrawString(Data.ItemLabel(m.Item), Theme.FSmall, bi, tx + iw, row.Y + 7);

                int score = Data.ScoreMon(m);
                double stv = Math.Max(0.5, Math.Min(5.0, score / 20.0 + Data.BuildBonus(m.Code)));
                float sx = row.Right - 108;
                Theme.DrawStars(g, sx, row.Y + 7, stv);
                using (var b = new SolidBrush(Theme.Dim))
                    g.DrawString("(" + stv.ToString("0.0") + ")", Theme.FSmall, b, sx + 62, row.Y + 8);
                y += 34;
            }
        }
        g.Restore(st);
        if (AutoScrollMinSize.Height != y + 6) AutoScrollMinSize = new Size(0, y + 6);
    }

    protected override void OnMouseDown(MouseEventArgs e)
    {
        if (e.Y >= 70)
        {
            for (int i = 0; i < 14; i++)
                if (ChipRect(i).Contains(e.Location)) { SelectedBox = i; Invalidate(); return; }
        }
        base.OnMouseDown(e);
    }
}

class DexPanel : PageBase
{
    readonly TextBox search = new TextBox();
    readonly ComboBox cType = new ComboBox(), cEv = new ComboBox(), cStar = new ComboBox(), cMap = new ComboBox();
    readonly ListView list = new ListView();
    readonly Timer fillTimer = new Timer();
    int sortCol = 0;   // default: by the displayed star value
    bool sortAsc = false;
    readonly List<string[]> pending = new List<string[]>();
    int pendingIndex;

    public DexPanel()
    {
        SetStyle(ControlStyles.UserPaint, true);

        var bar = new FlowLayoutPanel();
        bar.Location = new Point(0, 60); bar.Width = 700; bar.Height = 42; bar.BackColor = Theme.Card;
        bar.Padding = new Padding(8, 7, 8, 0);
        search.Width = 200; search.BackColor = Color.White; search.ForeColor = Theme.Text; search.BorderStyle = BorderStyle.FixedSingle;
        cType.Width = 90; cEv.Width = 90; cStar.Width = 90; cMap.Width = 150;
        foreach (var c in new[] { cType, cEv, cStar, cMap })
        {
            c.DropDownStyle = ComboBoxStyle.DropDownList;
            c.BackColor = Color.White; c.ForeColor = Theme.Text;
        }
        cType.Items.Add("全部属性");
        foreach (var t in Data.TypeNames) cType.Items.Add(t);
        cEv.Items.Add("全部努力值");
        foreach (var t in Data.StatName) cEv.Items.Add(t);
        cStar.Items.Add("全部星级"); cStar.Items.Add("≥4.5★"); cStar.Items.Add("≥4★"); cStar.Items.Add("≥3.5★"); cStar.Items.Add("≥3★");
        cMap.Items.Add("全部地点");
        foreach (var mline in Data.Maps)
        {
            int c2 = mline.LastIndexOf(':');
            if (c2 > 0) cMap.Items.Add(mline.Substring(0, c2));
        }

        // selection BEFORE wiring events, so we do not refill several times at startup
        cType.SelectedIndex = 0; cEv.SelectedIndex = 0; cStar.SelectedIndex = 0; cMap.SelectedIndex = 0;

        search.TextChanged += (s2, e2) => Fill();
        cType.SelectedIndexChanged += (s2, e2) => Fill();
        cEv.SelectedIndexChanged += (s2, e2) => Fill();
        cStar.SelectedIndexChanged += (s2, e2) => Fill();
        cMap.SelectedIndexChanged += (s2, e2) => Fill();

        bar.Controls.Add(search); bar.Controls.Add(cType); bar.Controls.Add(cEv); bar.Controls.Add(cStar); bar.Controls.Add(cMap);
        cStar.Visible = Data.ShowAi;
        list.Location = new Point(0, 102); list.Width = 700; list.Height = 540;
        list.View = View.Details; list.FullRowSelect = true;
        list.BackColor = Theme.Card; list.ForeColor = Theme.Text; list.GridLines = false;
        SetupColumns();
        list.MouseDown += (s2, e2) =>
        {
            if (e2.Clicks < 2) return;
            if (list.SelectedItems.Count == 0) return;
            int code;
            if (!int.TryParse(list.SelectedItems[0].Tag != null ? list.SelectedItems[0].Tag.ToString() : "", out code) || code <= 0)
            {
                MessageBox.Show("这个改版里没有这只宝可梦的数据", "提示", MessageBoxButtons.OK, MessageBoxIcon.Information);
                return;
            }
            if (DexDetailForm.Current != null && !DexDetailForm.Current.IsDisposed)
            {
                DexDetailForm.Current.SetCode(code);
                DexDetailForm.Current.Activate();
            }
            else
            {
                var f = new DexDetailForm(code);
                DexDetailForm.Current = f;
                f.StartPosition = FormStartPosition.Manual;
                var cp = Cursor.Position;
                f.Location = new Point(cp.X - f.Width - 12, cp.Y - 24);
                f.Show(this);
            }
        };
        list.ColumnClick += (s2, e2) =>
        {
            if (sortCol == e2.Column) sortAsc = !sortAsc;
            else { sortCol = e2.Column; sortAsc = true; }
            Fill();
        };
        Controls.Add(list); Controls.Add(bar);

        fillTimer.Interval = 16;
        fillTimer.Tick += (s2, e2) => PumpFill();
        Fill();
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        e.Graphics.Clear(Theme.Bg);
        PaintHeader(e.Graphics);
    }

    protected override void OnResize(EventArgs e)
    {
        base.OnResize(e);
        foreach (Control c in Controls)
        {
            if (c is FlowLayoutPanel) { c.Width = Width; c.Left = 0; }
            if (c is ListView)
            {
                c.Width = Width; c.Left = 0; c.Height = Math.Max(80, Height - 102);
                var lv = (ListView)c;
                int fixedW = (Data.ShowAi ? 44 : 0) + 100 + 80 + 90 + 100 + 46;
                int locW = Math.Max(120, Width - fixedW - 24);
                int ci = 0;
                if (Data.ShowAi) lv.Columns[ci++].Width = 44;
                lv.Columns[ci++].Width = 100;
                lv.Columns[ci++].Width = 80;
                lv.Columns[ci++].Width = 90;
                lv.Columns[ci++].Width = locW;
                lv.Columns[ci++].Width = 100;
                lv.Columns[ci++].Width = 46;
            }
        }
    }

    bool Match(string[] row, string q, string ty, string ev, string map, double minStar)
    {
        if (row.Length < 8) return false;
        int dcode = -1;
        if (row.Length >= 9) int.TryParse(row[8], out dcode);
        if (minStar > 0 && Data.DexStarValue(dcode, row[0]) < minStar) return false;
        if (ty != null && Array.IndexOf(row[2].Split('/'), ty) < 0) return false;
        if (ev != null && row[3].IndexOf(ev) < 0) return false;
        if (map != null && ("|" + row[7] + "|").IndexOf("|" + map + "|") < 0) return false;
        if (q.Length > 0 && (row[1] + row[2] + row[3] + row[4] + row[5]).IndexOf(q, StringComparison.OrdinalIgnoreCase) < 0) return false;
        return true;
    }

    void Fill()
    {
        string q = search.Text.Trim();
        string ty = cType.SelectedIndex > 0 ? (string)cType.SelectedItem : null;
        string ev = cEv.SelectedIndex > 0 ? (string)cEv.SelectedItem : null;
        string map = cMap.SelectedIndex > 0 ? (string)cMap.SelectedItem : null;
        double minStar = 0;
        if (cStar.SelectedIndex > 0) minStar = double.Parse(((string)cStar.SelectedItem).Replace("≥", "").Replace("★", ""));

        pending.Clear();
        foreach (var row in Data.Dex)
            if (Match(row, q, ty, ev, map, minStar)) pending.Add(row);
        if (sortCol >= 0) pending.Sort(CompareRows);
        pendingIndex = 0;

        list.BeginUpdate();
        list.Items.Clear();
        list.EndUpdate();

        PumpFill();
        if (pendingIndex < pending.Count) fillTimer.Start();
    }

    public void SetupColumns()
    {
        list.Columns.Clear();
        if (Data.ShowAi) list.Columns.Add("星", 44);
        list.Columns.Add("名称", 100); list.Columns.Add("属性", 80);
        list.Columns.Add("努力值", 90); list.Columns.Add("出现地点", 250); list.Columns.Add("推荐培养", 100);
        list.Columns.Add("上限", 46);
    }

    ListViewItem MakeRow(string[] row)
    {
        int rcode = -1;
        if (row.Length >= 9) int.TryParse(row[8], out rcode);
        string star = Data.DexStarValue(rcode, row[0]).ToString("0.0");
        string dir = row[5];   // keep the curated recommendation until RecommendDir is verified
        string[] cells = Data.ShowAi
            ? new[] { star, row[1], row[2], row[3], row[4], dir, row[6] }
            : new[] { row[1], row[2], row[3], row[4], dir, row[6] };
        int code2 = rcode > 0 ? rcode : Data.CodeOf(row[1]);
        var item = new ListViewItem(cells);
        item.Tag = code2;
        return item;
    }

    public void ApplyAiVisibility()
    {
        cStar.Visible = Data.ShowAi;
        if (!Data.ShowAi && cStar.SelectedIndex != 0) cStar.SelectedIndex = 0;
        SetupColumns();
        Fill();
    }

    public void Preload()
    {
        CreateControl();
        list.CreateControl();
        FillAll();
    }

    void FillAll()
    {
        string q = search.Text.Trim();
        string ty = cType.SelectedIndex > 0 ? (string)cType.SelectedItem : null;
        string ev = cEv.SelectedIndex > 0 ? (string)cEv.SelectedItem : null;
        string map = cMap.SelectedIndex > 0 ? (string)cMap.SelectedItem : null;
        double minStar = 0;
        if (cStar.SelectedIndex > 0) minStar = double.Parse(((string)cStar.SelectedItem).Replace("≥", "").Replace("★", ""));
        fillTimer.Stop();
        list.BeginUpdate();
        list.Items.Clear();
        foreach (var row in Data.Dex)
        {
            if (!Match(row, q, ty, ev, map, minStar)) continue;
            {
                list.Items.Add(MakeRow(row));
            }
        }
        list.EndUpdate();
        pending.Clear();
        pendingIndex = 0;
    }

    double RowStar(string[] row)
    {
        int rcode = -1;
        if (row.Length >= 9) int.TryParse(row[8], out rcode);
        return Data.DexStarValue(rcode, row[0]);
    }

    int CompareRows(string[] a, string[] b)
    {
        int c = sortCol;
        bool starCol = Data.ShowAi && c == 0;
        int idx = Data.ShowAi ? c : c + 1;
        int r;
        if (starCol) r = RowStar(a).CompareTo(RowStar(b));
        else if (c == (Data.ShowAi ? 6 : 5))
        {
            int x, y;
            int.TryParse(a[idx], out x); int.TryParse(b[idx], out y);
            r = x.CompareTo(y);
        }
        else if (idx >= 0 && idx < a.Length && idx < b.Length)
            r = string.Compare(a[idx], b[idx], StringComparison.CurrentCulture);
        else r = 0;
        return sortAsc ? r : -r;
    }

    void PumpFill()
    {
        list.BeginUpdate();
        int n = 0;
        while (pendingIndex < pending.Count && n < 60)
        {
            var row = pending[pendingIndex++];
            list.Items.Add(MakeRow(row));
            n++;
        }
        list.EndUpdate();
        if (pendingIndex >= pending.Count) fillTimer.Stop();
    }
}

class SettingsPanel : PageBase
{
    public readonly TextBox exePath = new TextBox();
    public readonly CheckBox showEnemy = new CheckBox();
    public readonly Button browse = new Button();
    public readonly Button apply = new Button();
    public readonly NumericUpDown numW = new NumericUpDown();
    public readonly NumericUpDown numH = new NumericUpDown();
    public readonly ComboBox cboProfile = new ComboBox();
    public readonly TextBox txtProfileName = new TextBox();
    public readonly TextBox offParty = new TextBox(), offEnemy = new TextBox(),
                            offLevel = new TextBox(), offPos = new TextBox();
    public readonly Button btnSaveAs = new Button();
    public readonly CheckBox chkAi = new CheckBox();
    public readonly CheckBox chkItem = new CheckBox();
    public readonly CheckBox chkDouble = new CheckBox();

    public SettingsPanel()
    {
        SetStyle(ControlStyles.UserPaint, true);
        var lbl1 = new Label(); lbl1.Text = "模拟器路径"; lbl1.ForeColor = Theme.Dim; lbl1.AutoSize = true;
        lbl1.Location = new Point(16, 60);
        exePath.Location = new Point(110, 56); exePath.Width = 330;
        exePath.BackColor = Color.White; exePath.ForeColor = Theme.Text; exePath.BorderStyle = BorderStyle.FixedSingle;
        browse.Text = "浏览"; browse.Location = new Point(450, 55); browse.Width = 60;
        apply.Text = "保存设置"; apply.Location = new Point(18, 240); apply.Width = 96; apply.Height = 30;
        foreach (var btn in new[] { browse, apply })
        {
            btn.FlatStyle = FlatStyle.Flat; btn.BackColor = Theme.Panel; btn.ForeColor = Color.White;
            btn.FlatAppearance.BorderColor = Theme.Line;
        }
        showEnemy.Text = "显示对手窗口"; showEnemy.ForeColor = Theme.Text; showEnemy.AutoSize = true;
        showEnemy.Location = new Point(16, 100);
        chkAi.Text = "智能抓捕分析（星级 / 推荐）"; chkAi.ForeColor = Theme.Text; chkAi.AutoSize = true;
        chkAi.Location = new Point(16, 126);
        chkItem.Text = "显示对手携带物品"; chkItem.ForeColor = Theme.Text; chkItem.AutoSize = true;
        chkItem.Location = new Point(16, 152);
        chkDouble.Text = "双打：显示第二个对手"; chkDouble.ForeColor = Theme.Text; chkDouble.AutoSize = true;
        chkDouble.Location = new Point(16, 178);
        Controls.Add(chkDouble);
        var tip = new Label(); tip.ForeColor = Theme.Dim; tip.AutoSize = true; tip.Location = new Point(16, 140);
        tip.Text = "路径留空则自动查找 mGBA。保存后下一次启动生效。";

        var lblOff = new Label(); lblOff.Text = "版本偏移（十六进制）"; lblOff.ForeColor = Theme.Text;
        lblOff.AutoSize = true; lblOff.Location = new Point(18, 214);
        cboProfile.Location = new Point(150, 210); cboProfile.Width = 160;
        cboProfile.DropDownStyle = ComboBoxStyle.DropDownList;
        txtProfileName.Location = new Point(320, 210); txtProfileName.Width = 110;
        txtProfileName.BackColor = Color.White;
        btnSaveAs.Text = "另存为"; btnSaveAs.Location = new Point(436, 209); btnSaveAs.Width = 66;
        btnSaveAs.FlatStyle = FlatStyle.Flat; btnSaveAs.BackColor = Theme.Panel; btnSaveAs.ForeColor = Color.White;
        btnSaveAs.FlatAppearance.BorderColor = Theme.Line;
        foreach (var tb in new[] { offParty, offEnemy, offLevel, offPos })
        {
            tb.Width = 78; tb.BackColor = Color.White; tb.BorderStyle = BorderStyle.FixedSingle;
        }
        offParty.Location = new Point(88, 242); offEnemy.Location = new Point(206, 242);
        offLevel.Location = new Point(324, 242); offPos.Location = new Point(442, 242);
        Label lo;
        lo = new Label(); lo.Text = "队伍"; lo.AutoSize = true; lo.ForeColor = Theme.Dim; lo.Location = new Point(56, 245);
        var lo2 = new Label(); lo2.Text = "敌方"; lo2.AutoSize = true; lo2.ForeColor = Theme.Dim; lo2.Location = new Point(174, 245);
        var lo3 = new Label(); lo3.Text = "等级"; lo3.AutoSize = true; lo3.ForeColor = Theme.Dim; lo3.Location = new Point(292, 245);
        var lo4 = new Label(); lo4.Text = "坐标"; lo4.AutoSize = true; lo4.ForeColor = Theme.Dim; lo4.Location = new Point(410, 245);
        Controls.Add(lblOff); Controls.Add(cboProfile); Controls.Add(txtProfileName);
        Controls.Add(btnSaveAs);
        Controls.Add(offParty); Controls.Add(offEnemy); Controls.Add(offLevel); Controls.Add(offPos);
        Controls.Add(lo); Controls.Add(lo2); Controls.Add(lo3); Controls.Add(lo4);

        var lblW = new Label(); lblW.Text = "宽度"; lblW.ForeColor = Theme.Dim; lblW.AutoSize = true;
        lblW.Location = new Point(16, 180);
        numW.Location = new Point(60, 176); numW.Width = 80;
        numW.Minimum = 380; numW.Maximum = 2400; numW.Value = 720;
        numW.BackColor = Color.White; numW.ForeColor = Theme.Text;
        var lblH = new Label(); lblH.Text = "高度"; lblH.ForeColor = Theme.Dim; lblH.AutoSize = true;
        lblH.Location = new Point(160, 180);
        numH.Location = new Point(204, 176); numH.Width = 80;
        numH.Minimum = 260; numH.Maximum = 1800; numH.Value = 720;
        numH.BackColor = Color.White; numH.ForeColor = Theme.Text;
        var lblHint = new Label(); lblHint.ForeColor = Theme.Dim; lblHint.AutoSize = true;
        lblHint.Location = new Point(300, 180);
        lblHint.Text = "改完点「保存设置」立即生效";
        Controls.Add(lbl1); Controls.Add(exePath); Controls.Add(browse); Controls.Add(apply); Controls.Add(showEnemy); Controls.Add(tip);
        Controls.Add(chkAi);
        Controls.Add(chkItem);
        Controls.Add(lblW); Controls.Add(numW); Controls.Add(lblH); Controls.Add(numH); Controls.Add(lblHint);
        foreach (Control c in Controls) c.Top += 26;
        // three switches, one per row, and everything below follows
        showEnemy.Top = 118;
        chkAi.Top = 146;
        chkItem.Top = 174;
        chkDouble.Top = 202;
        tip.Top = 228;
        lblW.Top = 258; numW.Top = 254; lblH.Top = 258; numH.Top = 254; lblHint.Top = 258;
        lblOff.Top = 292; cboProfile.Top = 288; txtProfileName.Top = 288; btnSaveAs.Top = 287;
        offParty.Top = 320; offEnemy.Top = 320; offLevel.Top = 320; offPos.Top = 320;
        lo.Top = 323; lo2.Top = 323; lo3.Top = 323; lo4.Top = 323;
        apply.Top = 356;
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        e.Graphics.Clear(Theme.Bg);
        PaintHeader(e.Graphics);
    }
}

class Hud : Form
{
    readonly PartyPanel partyPage = new PartyPanel();
    readonly BoxPanel boxPage = new BoxPanel();
    readonly DexPanel dexPage = new DexPanel();
    readonly SettingsPanel setPage = new SettingsPanel();
    readonly EnemyForm enemyForm = new EnemyForm();
    readonly EnemyForm enemyForm2 = new EnemyForm();
    int enemy2AtX = int.MinValue, enemy2AtY = int.MinValue;
    readonly Timer timer = new Timer();
    int activeTab;
    int battleX = -1, battleY = -1;
    byte[] enemySnap = new byte[0];
    uint hiddenPid;
    bool snapInit;

    const string DefProfile = "默认（5.0EX+BW 修复版）";
    readonly Dictionary<string, int[]> profiles = new Dictionary<string, int[]>();
    readonly List<string> profileOrder = new List<string>();
    string activeProfile = DefProfile;
    bool loadingSettings;
    int mainX = int.MinValue, mainY = int.MinValue, enemyX = int.MinValue, enemyY = int.MinValue;

    public Hud()
    {
        Text = "漆黑的魅影 HUD";
        this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.None;
        FormBorderStyle = FormBorderStyle.None;
        BackColor = Theme.Bg;
        Width = 720; Height = 720;
        StartPosition = FormStartPosition.Manual;
        Location = new Point(Screen.PrimaryScreen.WorkingArea.Right - 640, 60);
        ShowInTaskbar = true;
        TopMost = true;
        DoubleBuffered = true;

        partyPage.Dock = DockStyle.Fill;
        boxPage.Dock = DockStyle.Fill;
        dexPage.Dock = DockStyle.Fill;
        setPage.Dock = DockStyle.Fill;
        Controls.Add(partyPage); Controls.Add(boxPage); Controls.Add(dexPage); Controls.Add(setPage);
        partyPage.CreateControl(); dexPage.CreateControl(); setPage.CreateControl();
        partyPage.Owner = this; boxPage.Owner = this; dexPage.Owner = this; setPage.Owner = this;

        LoadSettings();
        SetTab(0);
        timer.Interval = 400;
        timer.Tick += (s, e) => Tick();
        timer.Start();
        Tick();
    }

    public void SetTab(int idx)
    {
        activeTab = idx;
        partyPage.ActiveTab = idx; boxPage.ActiveTab = idx; dexPage.ActiveTab = idx; setPage.ActiveTab = idx;
        partyPage.Visible = idx == 0;
        boxPage.Visible = idx == 1;
        dexPage.Visible = idx == 2;
        setPage.Visible = idx == 3;
        if (idx == 0) partyPage.BringToFront();
        if (idx == 1) boxPage.BringToFront();
        if (idx == 2) dexPage.BringToFront();
        if (idx == 3) setPage.BringToFront();
        if (idx != 0) partyPage.SendToBack();
        if (idx != 1) boxPage.SendToBack();
        if (idx != 2) dexPage.SendToBack();
        if (idx != 3) setPage.SendToBack();
        partyPage.Invalidate(); boxPage.Invalidate(); dexPage.Invalidate(); setPage.Invalidate();
    }

    void Tick()
    {
        if (Bridge.RefreshData())
        {
            Bridge.RefreshBattle();
            Bridge.RefreshEnemy();
            Bridge.RefreshBoxes();
            UpdateEnemyVisibility();
        }
        else Bridge.Enemy = null;
        if (activeTab == 0) partyPage.Invalidate();
        if (activeTab == 1) boxPage.Invalidate();

        if (enemyForm.Visible) enemyForm.Invalidate();
    }

    void UpdateEnemyVisibility()
    {
        if (WindowState == FormWindowState.Minimized)
        {
            enemyForm.Visible = false;
            enemyForm2.Visible = false;
            Bridge.FightActive = false;
            return;
        }
        var en = Bridge.Enemy;
        Bridge.FightActive = false;
        if (en == null) { enemyForm.Visible = false; enemyForm2.Visible = false; return; }
        int px, py;

        // A leftover record from the last battle survives in memory, so on the first tick we
        // treat it as "already seen": the panel stays hidden until the record actually changes.
        if (!snapInit)
        {
            snapInit = true;
            enemySnap = Bridge.EnemyRaw != null ? (byte[])Bridge.EnemyRaw.Clone() : null;
            if (Bridge.ReadPos(out px, out py)) { battleX = px; battleY = py; }
            // no pid lock: if we start in the middle of a battle the panel should show at once;
            // a leftover record from an old fight disappears as soon as the player walks a tile.
        }
        // new opponent / HP change => a real battle is running again
        if (Bridge.EnemyRaw != null && enemySnap != null && Diff(Bridge.EnemyRaw, enemySnap))
        {
            enemySnap = (byte[])Bridge.EnemyRaw.Clone();
            hiddenPid = 0;
            if (Bridge.ReadPos(out px, out py)) { battleX = px; battleY = py; }
        }
        if (Bridge.ReadPos(out px, out py) && battleX >= 0 && (px != battleX || py != battleY))
        {
            hiddenPid = en.Pid; battleX = -1;
            enemyForm.Visible = false;
            enemyForm2.Visible = false;
            return;
        }
        if (en.Pid == hiddenPid) { enemyForm.Visible = false; enemyForm2.Visible = false; return; }
        Bridge.FightActive = true;
        battleX = px; battleY = py;
        enemyForm.Visible = setPage.showEnemy.Checked;

        // double battle: second opponent in its own window, placed once per fight
        bool show2 = enemyForm.Visible && Data.ShowDouble && Bridge.Enemy2 != null
                     && Bridge.EnemyActive >= 2;
        bool was2 = enemyForm2.Visible;
        if (show2)
        {
            if (!was2)
            {
                var screen = Screen.FromControl(enemyForm).WorkingArea;
                int wantX = enemyForm.Left, wantY = enemyForm.Bottom + 8;
                if (wantY + enemyForm2.Height > screen.Bottom)
                {
                    wantX = enemyForm.Right + 8;
                    wantY = Math.Max(screen.Top, enemyForm.Top);
                    if (wantX + enemyForm2.Width > screen.Right)
                    {
                        wantX = Math.Max(screen.Left, enemyForm.Left - enemyForm2.Width - 8);
                    }
                }
                enemyForm2.Location = new Point(wantX, wantY);
            }
            enemyForm2.Visible = true;
        }
        else enemyForm2.Visible = false;
        if (enemyForm.Visible && !enemyForm.IsDisposed && enemyX == int.MinValue)
        {
            enemyForm.Location = new Point(Location.X, Location.Y + Height + 8);
            enemyX = enemyForm.Location.X;
            enemyY = enemyForm.Location.Y;
        }
    }

    static bool Diff(byte[] a, byte[] b)
    {
        if (a == null || b == null || a.Length != b.Length) return a != b;
        for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return true;
        return false;
    }

    static bool ParseHexInt(string s, out int v)
    {
        v = 0;
        if (s == null) return false;
        s = s.Trim();
        if (s.StartsWith("0x", StringComparison.OrdinalIgnoreCase)) s = s.Substring(2);
        try { v = int.Parse(s, System.Globalization.NumberStyles.HexNumber); return true; }
        catch { return false; }
    }

    static string Hex(int v) { return "0x" + v.ToString("X"); }

    void ShowProfile(string name)
    {
        int[] v;
        if (!profiles.TryGetValue(name, out v)) return;
        loadingSettings = true;
        setPage.offParty.Text = Hex(v[0]);
        setPage.offEnemy.Text = Hex(v[1]);
        setPage.offLevel.Text = Hex(v[2]);
        setPage.offPos.Text = Hex(v[3]);
        setPage.txtProfileName.Text = name;
        loadingSettings = false;
        activeProfile = name;
        Bridge.ApplyOffsets(v[0], v[1], v[2], v[3]);
    }

    void LoadSettings()
    {
        var path = System.IO.Path.Combine(Application.StartupPath, "hud.ini");
        bool show = true;
        bool aiOn = false;
        bool itemOn = true;
        bool dblOn = false;
        string exe = "";
        string sav = "";
        int cfgW = 0, cfgH = 0;
        var names = new List<string>();
        var raw = new Dictionary<string, int[]>();
        try
        {
            if (System.IO.File.Exists(path))
                foreach (var ln in System.IO.File.ReadAllLines(path))
                {
                    int i = ln.IndexOf('=');
                    if (i <= 0) continue;
                    string k = ln.Substring(0, i).Trim(), v = ln.Substring(i + 1).Trim();
                    if (k == "showEnemy") show = v == "1";
                    if (k == "aiAnalysis") aiOn = v != "0";
                    if (k == "enemyItem") itemOn = v != "0";
                    if (k == "enemy2") dblOn = v == "1";
                    if (k == "emulator") exe = v;
                    if (k == "sav") sav = v;
                    int iv;
                    if (k == "mainX" && int.TryParse(v, out iv)) mainX = iv;
                    if (k == "mainY" && int.TryParse(v, out iv)) mainY = iv;
                    if (k == "enemyX" && int.TryParse(v, out iv)) enemyX = iv;
                    if (k == "enemyY" && int.TryParse(v, out iv)) enemyY = iv;
                    if (k == "mainW" && int.TryParse(v, out iv)) cfgW = iv;
                    if (k == "mainH" && int.TryParse(v, out iv)) cfgH = iv;
                    if (k == "profileActive") activeProfile = v;
                    if (k == "profiles")
                    {
                        foreach (var n in v.Split(';'))
                            if (n.Trim().Length > 0 && !names.Contains(n.Trim())) names.Add(n.Trim());
                        continue;
                    }
                    if (k.StartsWith("profile.", StringComparison.Ordinal))
                    {
                        string rest = k.Substring(8);
                        int dot = rest.LastIndexOf('.');
                        if (dot <= 0) continue;
                        string pname = rest.Substring(0, dot), field = rest.Substring(dot + 1);
                        int hv;
                        if (!ParseHexInt(v, out hv)) continue;
                        int[] arr;
                        if (!raw.TryGetValue(pname, out arr)) { arr = new int[4]; raw[pname] = arr; }
                        if (field == "party") arr[0] = hv;
                        if (field == "enemy") arr[1] = hv;
                        if (field == "level") arr[2] = hv;
                        if (field == "pos") arr[3] = hv;
                    }
                }
        }
        catch { }

        profiles.Clear();
        profileOrder.Clear();
        if (!names.Contains(DefProfile)) names.Insert(0, DefProfile);

        foreach (var n in names)
        {
            int[] v;
            if (!raw.TryGetValue(n, out v)) v = new int[] { 0x244EC, 0x258, 0x54, 0x12E74 };
            if (n == DefProfile && v[0] == 0 && v[1] == 0) v = new int[] { 0x244EC, 0x258, 0x54, 0x12E74 };
            profiles[n] = v;
            profileOrder.Add(n);
        }
        if (!profiles.ContainsKey(activeProfile)) activeProfile = DefProfile;

        loadingSettings = true;
        setPage.cboProfile.Items.Clear();
        foreach (var n in profileOrder) setPage.cboProfile.Items.Add(n);
        setPage.cboProfile.SelectedItem = activeProfile;
        if (setPage.cboProfile.SelectedIndex < 0) setPage.cboProfile.SelectedIndex = 0;
        loadingSettings = false;

        setPage.showEnemy.Checked = show;
        setPage.chkAi.Checked = aiOn;
        Data.ShowAi = aiOn;
        // columns were built in the DexPanel ctor with the default (off); rebuild them now
        dexPage.ApplyAiVisibility();
        setPage.chkItem.Checked = itemOn;
        Data.ShowEnemyItem = itemOn;
        setPage.chkDouble.Checked = dblOn;
        Data.ShowDouble = dblOn;
        setPage.exePath.Text = exe;
        if (cfgW > 0) { Width = cfgW; setPage.numW.Value = cfgW; }
        if (cfgH > 0) { Height = cfgH; setPage.numH.Value = cfgH; }
        if (mainX != int.MinValue && mainY != int.MinValue) Location = new Point(mainX, mainY);
        if (enemyX != int.MinValue && enemyY != int.MinValue) enemyForm.Location = new Point(enemyX, enemyY);
        enemyForm.Moved = SaveSettings;
        enemyForm2.Slot = 1;
        enemyForm2.Visible = false;
        if (exe.Length > 0)
        {
            try { Bridge.ProcName = System.IO.Path.GetFileNameWithoutExtension(exe); } catch { }
        }
        if (sav.Length > 0 && System.IO.File.Exists(sav)) Bridge.SavPath = sav;
        else
        {
            try
            {
                var candList = new List<string>();
                candList.AddRange(System.IO.Directory.GetFiles(Application.StartupPath, "*.sav"));
                try
                {
                    string parentDir = System.IO.Path.GetDirectoryName(Application.StartupPath);
                    if (parentDir != null && System.IO.Directory.Exists(parentDir))
                        candList.AddRange(System.IO.Directory.GetFiles(parentDir, "*.sav"));
                }
                catch { }
                var cand = candList.ToArray();
                var pref = new List<string>();
                foreach (var c in cand)
                    if (System.IO.Path.GetFileName(c).Contains("漆黑")) pref.Add(c);
                if (pref.Count > 0) cand = pref.ToArray();
                if (cand.Length == 1) Bridge.SavPath = cand[0];
                else if (cand.Length > 1)
                {
                    string newest = cand[0];
                    foreach (var c in cand)
                        if (System.IO.File.GetLastWriteTime(c) > System.IO.File.GetLastWriteTime(newest)) newest = c;
                    Bridge.SavPath = newest;
                }
            }
            catch { }
        }
        Bridge.DropStaleCache();
        Bridge.LoadCachedBoxes();
        ShowProfile(activeProfile);

        setPage.showEnemy.CheckedChanged += (s2, e2) => SaveSettings();
        setPage.chkAi.CheckedChanged += (s2, e2) => { Data.ShowAi = setPage.chkAi.Checked; dexPage.ApplyAiVisibility(); SaveSettings(); };
        setPage.chkItem.CheckedChanged += (s2, e2) => { Data.ShowEnemyItem = setPage.chkItem.Checked; SaveSettings(); };
        setPage.chkDouble.CheckedChanged += (s2, e2) => { Data.ShowDouble = setPage.chkDouble.Checked; SaveSettings(); };
        setPage.cboProfile.SelectedIndexChanged += (s2, e2) =>
        {
            if (loadingSettings) return;
            string n = setPage.cboProfile.SelectedItem as string;
            if (n != null) ShowProfile(n);
        };
        setPage.btnSaveAs.Click += (s2, e2) =>
        {
            string n = setPage.txtProfileName.Text.Trim();
            if (n.Length == 0) n = "配置" + (profileOrder.Count + 1);
            int a, b2, c2, d2;
            if (!ParseHexInt(setPage.offParty.Text, out a)) return;
            if (!ParseHexInt(setPage.offEnemy.Text, out b2)) return;
            if (!ParseHexInt(setPage.offLevel.Text, out c2)) return;
            if (!ParseHexInt(setPage.offPos.Text, out d2)) return;
            profiles[n] = new int[] { a, b2, c2, d2 };
            if (!profileOrder.Contains(n)) profileOrder.Add(n);
            loadingSettings = true;
            setPage.cboProfile.Items.Clear();
            foreach (var item in profileOrder) setPage.cboProfile.Items.Add(item);
            setPage.cboProfile.SelectedItem = n;
            loadingSettings = false;
            activeProfile = n;
            Bridge.ApplyOffsets(a, b2, c2, d2);
            SaveSettings();
        };
        setPage.apply.Click += (s2, e2) =>
        {
            Width = (int)setPage.numW.Value;
            Height = (int)setPage.numH.Value;
            int a, b2, c2, d2;
            if (ParseHexInt(setPage.offParty.Text, out a) && ParseHexInt(setPage.offEnemy.Text, out b2) &&
                ParseHexInt(setPage.offLevel.Text, out c2) && ParseHexInt(setPage.offPos.Text, out d2))
            {
                profiles[activeProfile] = new int[] { a, b2, c2, d2 };
                Bridge.ApplyOffsets(a, b2, c2, d2);
            }
            SaveSettings();
        };
        setPage.browse.Click += (s2, e2) =>
        {
            var dlg = new OpenFileDialog();
            dlg.Filter = "可执行文件|*.exe";
            if (dlg.ShowDialog() == DialogResult.OK) setPage.exePath.Text = dlg.FileName;
        };
    }

    void SaveSettings()
    {
        var path = System.IO.Path.Combine(Application.StartupPath, "hud.ini");
        try
        {
            var sb = new StringBuilder();
            sb.AppendLine("emulator=" + setPage.exePath.Text.Trim());
            sb.AppendLine("showEnemy=" + (setPage.showEnemy.Checked ? "1" : "0"));
            sb.AppendLine("aiAnalysis=" + (setPage.chkAi.Checked ? "1" : "0"));
            sb.AppendLine("enemyItem=" + (setPage.chkItem.Checked ? "1" : "0"));
            sb.AppendLine("enemy2=" + (setPage.chkDouble.Checked ? "1" : "0"));
            sb.AppendLine("mainX=" + Location.X);
            sb.AppendLine("mainY=" + Location.Y);
            sb.AppendLine("mainW=" + (int)setPage.numW.Value);
            sb.AppendLine("mainH=" + (int)setPage.numH.Value);
            sb.AppendLine("enemyX=" + enemyForm.Location.X);
            sb.AppendLine("enemyY=" + enemyForm.Location.Y);
            sb.AppendLine("profiles=" + string.Join(";", profileOrder.ToArray()));
            sb.AppendLine("profileActive=" + activeProfile);
            foreach (var kv in profiles)
            {
                sb.AppendLine("profile." + kv.Key + ".party=" + Hex(kv.Value[0]));
                sb.AppendLine("profile." + kv.Key + ".enemy=" + Hex(kv.Value[1]));
                sb.AppendLine("profile." + kv.Key + ".level=" + Hex(kv.Value[2]));
                sb.AppendLine("profile." + kv.Key + ".pos=" + Hex(kv.Value[3]));
            }
            System.IO.File.WriteAllText(path, sb.ToString(), Encoding.UTF8);
        }
        catch { }
    }

    protected override void OnShown(EventArgs e)
    {
        base.OnShown(e);
        int keep = activeTab;   // SetTab changes activeTab, so restore the original one
        SetTab(2);
        dexPage.Preload();
        SetTab(keep);
    }

    protected override void OnResize(EventArgs e)
    {
        base.OnResize(e);
        // keep the opponent window in sync when the HUD is minimized from the taskbar
        if (enemyForm != null && WindowState == FormWindowState.Minimized) enemyForm.Visible = false;
    }

    public void MinimizeHud()
    {
        enemyForm.Visible = false;
        WindowState = FormWindowState.Minimized;
    }

    protected override void WndProc(ref Message m)
    {
        base.WndProc(ref m);
        if (m.Msg == 0x232) SaveSettings();
    }

    [STAThread]
    static void Main(string[] args)
    {
        if (args != null && args.Length > 1 && args[0] == "--detail")
        {
            int dc;
            if (int.TryParse(args[1], out dc))
            {
                Application.Run(new DexDetailForm(dc));
                return;
            }
        }
        if (args != null && args.Length > 0 && args[0] == "--enemytest")
        {
            Bridge.dumpMode = true;
            Bridge.RefreshData();
            Bridge.EnemyParty = new List<Mon>();
            int[] codes = { 95, 320, 246, 74, 75, 76 };
            int[] levels = { 15, 15, 18, 22, 24, 26 };
            int[] hps = { 0, 0, 50, 40, 44, 60 };
            for (int i = 0; i < 6; i++)
            {
                var fm = new Mon();
                fm.Code = codes[i];
                fm.Level = levels[i];
                fm.MaxHp = hps[i] + 10;
                fm.Hp = hps[i];
                fm.Pid = (uint)(0x1000 + i * 37);
                fm.Nature = i % 25;
                fm.Item = 0;
                fm.Moves4 = new int[] { 33, 0, 0, 0 };
                Bridge.EnemyParty.Add(fm);
            }
            Bridge.EnemySelect = 2;
            Bridge.Enemy = Bridge.EnemyParty[2];
            var ef = new EnemyForm();
            ef.Slot = 0;
            ef.Show();
            Application.Run(ef);
            return;
        }
        if (args != null && args.Length > 0 && args[0] == "--dump")
        {
            Bridge.dumpMode = true;
            Bridge.RefreshData();
            Bridge.RefreshBattle();
            Bridge.RefreshEnemy();
            var sb = new System.Text.StringBuilder();
            sb.AppendLine(Bridge.DumpLog.ToString());
            sb.AppendLine(Bridge.DumpRanges());
            sb.AppendLine("chosen partyBase=0x" + Bridge.PartyBase.ToString("X"));
            sb.AppendLine("catchBits=" + (Data.CatchBits == null ? "null" : BitConverter.ToString(Data.CatchBits).Replace("-", "").Substring(0, 24)));
            foreach (var pm in Bridge.Party)
                sb.AppendLine("party caught: " + Data.MonName(pm.Code) + " code=" + pm.Code + " dex=" + (Data.DexIdx.ContainsKey(pm.Code) ? Data.DexIdx[pm.Code].ToString() : "?") + " caught=" + Bridge.IsCaught(pm.Code));
            var allBits = new List<int>();
            if (Data.CatchBits != null)
                for (int i = 0; i < Data.CatchBits.Length * 8 && i < 411; i++)
                    if (((Data.CatchBits[i / 8] >> (i % 8)) & 1) == 1) allBits.Add(i + 1);
            sb.AppendLine("caught dex list: " + string.Join(",", allBits));
            sb.AppendLine("caught 277=" + Bridge.IsCaught(277) + " 392=" + Bridge.IsCaught(392) + " 95=" + Bridge.IsCaught(95) + " 1=" + Bridge.IsCaught(1));
            foreach (var row in Data.Dex)
            {
                int rc = -1;
                if (row.Length >= 9) int.TryParse(row[8], out rc);
                if (rc <= 0) continue;
                string rd = Data.RecommendDir(rc);
                if (rd.Length > 0 && rd != row[5]) sb.AppendLine("dir " + row[1] + ": 站=" + row[5] + " 算=" + rd);
            }
            foreach (var cc in new[] { 1, 25, 398, 63, 74, 392, 291 })
                sb.AppendLine("bonus " + Data.MonName(cc) + " dir=" + Data.RecommendDir(cc) + " = " + Data.BuildBonus(cc).ToString("0.00") + " stars=" + Data.DexStarValue(cc, "1.5").ToString("0.0"));
            sb.AppendLine("battleBase=0x" + Bridge.BattleBase.ToString("X"));
            sb.AppendLine("enemySlot=" + Bridge.EnemySlot + " slotB=" + Bridge.EnemySlotB + " cur=" + (Bridge.Enemy != null ? Data.MonName(Bridge.Enemy.Code) : "-"));
            sb.AppendLine("enemyParty=" + Bridge.EnemyParty.Count + " enemy=" + (Bridge.Enemy != null ? 1 : 0) + " enemy2=" + (Bridge.Enemy2 != null ? 1 : 0));
            {
                var rawAll = new byte[600];
                if (Bridge.ReadBytes(Bridge.PartyBase + Bridge.OffEnemy, rawAll, 600))
                    for (int ei = 0; ei < 6; ei++)
                    {
                        uint pid = Bridge.U32(rawAll, ei * 100);
                        uint otid = Bridge.U32(rawAll, ei * 100 + 4);
                        int lv0 = rawAll[ei * 100 + 0x54];
                        int hp0 = rawAll[ei * 100 + 0x56] | (rawAll[ei * 100 + 0x57] << 8);
                        Mon emm;
                        int code0 = -1;
                        if (Bridge.ParseMon(rawAll, ei * 100, out emm)) code0 = emm.Code;
                        sb.AppendLine("enemyslot" + ei + " pid=0x" + pid.ToString("X") + " otid=0x" + otid.ToString("X") +
                            " rawLv=" + lv0 + " rawHp=" + hp0 + " code=" + code0);
                    }
            }
            foreach (var ee in Bridge.EnemyParty)
                sb.AppendLine(string.Format("  enemy Lv{0} HP {1}/{2}", ee.Level, ee.Hp, ee.MaxHp));
            Bridge.RefreshBoxes();
            if (Bridge.BattleBase > 0)
            {
                var bb = new byte[0x400];
                if (Bridge.ReadBytes(Bridge.BattleBase, bb, bb.Length))
                    for (int bi = 0; bi < 4; bi++)
                    {
                        int sp = bb[bi * 0x58] | (bb[bi * 0x58 + 1] << 8);
                        int hp = bb[bi * 0x58 + 0x28] | (bb[bi * 0x58 + 0x29] << 8);
                        int mx = bb[bi * 0x58 + 0x2C] | (bb[bi * 0x58 + 0x2D] << 8);
                        int lv = bb[bi * 0x58 + 0x2A];
                        sb.AppendLine("battler" + bi + " sp=" + sp + " hp=" + hp + "/" + mx + " lv=" + lv);
                    }
            }
            sb.AppendLine("boxBase=0x" + Bridge.BoxBase.ToString("X") + " fresh=" + Bridge.BoxesFresh + " src=" + Bridge.BoxSource + " sav=" + Bridge.SavPath);
            for (int bi = 0; bi < 14; bi++)
                sb.AppendLine("box" + (bi + 1) + "=" + (Bridge.BoxMons[bi] == null ? -1 : Bridge.BoxMons[bi].Count));
            foreach (var m in Bridge.Party)
                sb.AppendLine(string.Format("  {0} Lv{1} HP {2}/{3}", Data.MonName(m.Code), m.Level, m.Hp, m.MaxHp));
            System.IO.File.WriteAllText(System.IO.Path.Combine(Application.StartupPath, "hud_dump.txt"), sb.ToString(), Encoding.UTF8);
            return;
        }
        Application.EnableVisualStyles();
        AppDomain.CurrentDomain.UnhandledException += (s2, e2) =>
        {
            try { System.IO.File.WriteAllText(Application.StartupPath + "\\crash.txt", e2.ExceptionObject.ToString()); } catch { }
        };
        try { Application.Run(new Hud()); }
        catch (Exception ex2)
        {
            try { System.IO.File.WriteAllText(Application.StartupPath + "\\crash.txt", ex2.ToString()); } catch { }
        }
    }
}

'''

out = CS
for k, v in P.items():
    out = out.replace('__' + k + '__', v)
ver = os.environ.get("HUD_VERSION", "1.3.1")
out = out.replace("__VERSION__", ver)
io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'HUD2.cs'), 'w', encoding='utf-8-sig', newline='\r\n').write(out)
print('HUD2.cs written, %d chars' % len(out))
