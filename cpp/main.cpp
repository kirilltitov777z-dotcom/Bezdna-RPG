// ParkourRunner RPG — action-RPG с видом сверху на C++ и raylib.
// Procedural графика, звук и геймплей. Без внешних ассетов.

#include "raylib.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <random>
#include <sstream>
#include <string>
#include <vector>

using std::string;
using std::vector;

static const int W = 960;
static const int H = 540;
static const int AW = 2000;
static const int AH = 1400;
static const int FPS = 60;

static std::mt19937 rng((unsigned)std::random_device{}());

static Color mk(int r, int g, int b) { return Color{(unsigned char)r, (unsigned char)g, (unsigned char)b, 255}; }

static const Color WH = {240, 240, 245, 255};
static const Color BK = {12, 12, 16, 255};
static const Color RD = {225, 62, 62, 255};
static const Color DR = {110, 26, 30, 255};
static const Color GD = {255, 202, 72, 255};
static const Color GN = {88, 220, 110, 255};
static const Color BL = {92, 170, 255, 255};
static const Color PU = {190, 110, 245, 255};
static const Color OR = {250, 150, 55, 255};
static const Color CY = {100, 220, 230, 255};
static const Color GY = {120, 122, 132, 255};
static const Color FL = {46, 43, 53, 255};
static const Color FL2 = {54, 50, 60, 255};
static const Color WA = {86, 78, 94, 255};
static const Color WAH = {116, 106, 126, 255};

static float cl(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
// прозрачность 0..255 (в raylib ColorAlpha ждёт 0..1 — поэтому своя обёртка)
static Color CA(Color c, float a) {
    a = cl(a, 0, 255);
    return Color{(unsigned char)c.r, (unsigned char)c.g, (unsigned char)c.b, (unsigned char)a};
}
static float dd(float ax, float ay, float bx, float by) { return std::hypot(ax - bx, ay - by); }
static float rndf(float a, float b) { return a + (float)rng() / (float)rng.max() * (b - a); }
static int rndi(int a, int b) { return a + (int)(rng() % (unsigned)(b - a + 1)); }
static int clampi(int v, int a, int b) { return v < a ? a : (v > b ? b : v); }

struct Item {
    int slot = 0;  // 0 weapon, 1 armor, 2 ring
    string name;
    string rarity;
    Color col = WH;
    float dmg = 0, armor = 0, hp = 0, crit = 0, spd = 0, score = 0;
};

static Color rarityColor(const string& r) {
    if (r == "Редкий") return {90, 165, 255, 255};
    if (r == "Эпический") return {205, 110, 255, 255};
    if (r == "Легендарный") return {255, 175, 55, 255};
    return {205, 205, 212, 255};
}

static Item makeItem(int floor, int slot = -1) {
    if (slot < 0) slot = rndi(0, 2);
    float q = (float)rng() / (float)rng.max();
    string rar = "Обычный";
    float mult = 1.0f;
    if (q > 0.97f) { rar = "Легендарный"; mult = 2.8f; }
    else if (q > 0.85f) { rar = "Эпический"; mult = 2.0f; }
    else if (q > 0.55f) { rar = "Редкий"; mult = 1.45f; }
    float k = 1.0f + floor * 0.16f;
    static const char* names[3][5] = {
        {"ржавый меч", "железный меч", "стальной топор", "рунический посох", "клинок рассвета"},
        {"тряпичная куртка", "кожаная броня", "железная броня", "драконий панцирь", "плащ стража"},
        {"кольцо удачи", "кольцо вампира", "кольцо скорости", "кольцо берсерка", "печать судьбы"},
    };
    Item it;
    it.slot = slot;
    it.rarity = rar;
    it.col = rarityColor(rar);
    it.name = names[slot][rndi(0, 4)];
    if (slot == 0) {
        it.dmg = rndf(2.5f, 5.5f) * mult * k;
        it.crit = rndf(0.01f, 0.05f) * mult;
    } else if (slot == 1) {
        it.armor = rndf(1.5f, 3.5f) * mult * k;
        it.hp = rndf(5, 12) * mult * k;
    } else {
        int b = rndi(0, 3);
        if (b == 0) it.crit = 0.03f * mult;
        else if (b == 1) it.hp = 8 * mult * k;
        else if (b == 2) it.spd = 12 * mult;
        else it.dmg = 2 * mult * k;
    }
    it.score = it.dmg * 3 + it.armor * 3 + it.hp * 0.5f + it.crit * 120 + it.spd * 0.5f;
    return it;
}

static Item defaultItem(int slot) {
    Item it;
    it.slot = slot;
    it.rarity = "Обычный";
    it.col = rarityColor("Обычный");
    it.name = slot == 0 ? "ржавый меч" : (slot == 1 ? "тряпичная куртка" : "пустое кольцо");
    if (slot == 0) { it.dmg = 3; it.crit = 0.02f; }
    if (slot == 1) { it.armor = 1; it.hp = 4; }
    return it;
}

struct Player {
    int cls = 0;
    string clsName;
    float x = AW / 2, y = AH / 2, vx = 0, vy = 0, kbx = 0, kby = 0, r = 13;
    float hp = 100, maxhp = 100, mana = 30, maxmana = 30, stam = 100;
    int hearts = 10;                  // всего сердец (база 10), кубы меняют в обе стороны
    float bdmg = 8, barm = 4, bcrit = 0.06f, bspd = 205;
    // накопленные бонусы от кубов-баффов (могут быть и отрицательными)
    int cDmg = 0, cArm = 0, cSpd = 0, cHearts = 0;
    float cCrit = 0;
    int level = 1, xp = 0, gold = 30;
    Item weapon = defaultItem(0), armorItem = defaultItem(1), ring = defaultItem(2);
    int potions = 2, apples = 1;
    float atkCd = 0, dashCd = 0, dash = 0, potionCd = 0, hurt = 0, anim = 0, face = 0;
    float abCd[4] = {0, 0, 0, 0};     // кулдауны 4 способностей
    float buffDmg = 0;                // временный прирост силы (боевой клич)
    bool moving = false, dead = false;
    float dmg = 8, armor = 4, crit = 0.06f, speed = 205;

    void recalc() {
        hearts = std::max(3, std::min(25, 10 + cHearts));
        maxhp = hearts * 10 + armorItem.hp + ring.hp + (level - 1) * 4;
        maxmana = 30 + (level - 1) * 4 + (cls == 2 ? 70 : 0);
        dmg = bdmg + weapon.dmg + ring.dmg + (level - 1) * 1.3f + cDmg + buffDmg;
        armor = barm + armorItem.armor + ring.armor + cArm;
        crit = std::min(0.75f, bcrit + weapon.crit + ring.crit + cCrit);
        speed = std::max(120.0f, bspd + ring.spd + cSpd);
        hp = std::min(hp, maxhp);
        mana = std::min(mana, maxmana);
    }
};

struct Enemy {
    int kind = 0;  // 0 slime, 1 skeleton, 2 orc, 3 mage, 4 boss
    bool boss = false, dead = false;
    float x = 0, y = 0, vx = 0, vy = 0, kbx = 0, kby = 0;
    float r = 14, hp = 20, maxhp = 20, speed = 80, dmg = 5, range = 0;
    Color col = GN;
    float anim = 0, cd = 0, hit = 0, burn = 0, slow = 0, abCd = 3.0f;
    int gold = 3, xp = 9;
    // боссовые способности
    int pattern = 0, patStep = 0;
    float patT = 0, tell = 0, charge = 0, chargeDmg = 0;
    string bossName;
};

struct Proj {
    float x = 0, y = 0, vx = 0, vy = 0, dmg = 0, life = 1.8f, r = 3;
    int pierce = 0;                    // сколько врагов ещё может пробить
    float hitT = 0, slowT = 0;         // пауза между целями; замедление при попадании
    bool friendly = true, crit = false, fire = false, dead = false;
    Color col = WH;
};

struct Pickup {
    bool dead = false;
    float x = 0, y = 0, life = 22, anim = 0;
    int kind = 0;  // 0 gold, 1 potion, 2 apple, 3 item, 4 куб-бафф
    int amount = 1;
    Item item;
};

struct Chest {
    bool opened = false;
    float x = 0, y = 0, anim = 0;
    int tier = 0;   // 0 обычный, 1 редкий, 2 легендарный
};

struct Zone {
    float x = 0, y = 0, r = 60, life = 0, tick = 0;
    int kind = 0;   // 0 метеор (задержка+взрыв), 1 шипы (DoT), 2 огненная волна
    bool hit = false, dead = false;
    Color col = OR;
};

struct CubeDef {
    const char* name;
    const char* good;
    const char* bad;
    Color col;
};

// 6 кубов-баффов: у каждого есть и плюс, и минус
static const CubeDef CUBES[6] = {
    {"КУБ СИЛЫ",    "+3 силы",              "-1 броня",        RD},
    {"КУБ ВЕТРА",   "+25 скорости, +2 силы", "-4 сердца",      CY},
    {"КУБ КАМНЯ",   "+5 брони",             "-15 скорости",    GY},
    {"КУБ ЖИЗНИ",   "+3 сердца",            "-2 силы",         GN},
    {"КУБ КРОВИ",   "+12% крита, +1 сила",  "-1 сердце",       GD},
    {"КУБ ТЬМЫ",    "+18% крита, +10 скорости", "-2 сердца",   PU},
};

struct Ach {
    const char* name;
    const char* desc;
};

static const Ach ACHS[10] = {
    {"Первая кровь",   "убить 10 врагов"},
    {"Мясник",         "убить 50 врагов"},
    {"Боссолом",       "убить первого босса"},
    {"Кубоман",        "собрать 5 кубов"},
    {"Открывашка",     "открыть 10 сундуков"},
    {"Богач",          "накопить 500 золота"},
    {"Опытный",        "достичь 5 уровня"},
    {"Незаметный",     "пройти этаж без единого урона"},
    {"Финал",          "пройти всю башню (12 этажей)"},
    {"Хардкор",        "пройти башню на харде"},
};

struct Part {
    float x = 0, y = 0, vx = 0, vy = 0, life = 0.5f, max = 0.5f;
    int size = 3;
    Color col = WH;
};

struct FText {
    float x = 0, y = 0, life = 0.9f;
    string s;
    Color col = WH;
    int size = 15;
};

struct Toast {
    string s;
    Color col = WH;
    float life = 3;
};

struct Line {
    string who;
    string s;
};

class Game {
public:
    void run() {
        InitWindow(W, H, "ParkourRunner RPG — C++");
        SetTargetFPS(FPS);
        InitAudioDevice();
        loadFont();
        makeSounds();
        bg = LoadRenderTexture(AW, AH);
        reset(0);
        state = "title";
        started = false;

        while (!WindowShouldClose()) {
            float dt = std::min(0.05f, GetFrameTime());
            handleInput();
            if (started && !paused && !shopOpen && !gameOver && state == "play") update(dt);
            draw();
        }
        UnloadRenderTexture(bg);
        for (Sound& s : sounds) UnloadSound(s);
        if (hasFont) UnloadFont(font);
        CloseAudioDevice();
        CloseWindow();
    }

private:
    Font font{};
    bool hasFont = false;
    vector<Sound> sounds;
    RenderTexture2D bg{};
    vector<Rectangle> walls;
    vector<Vector2> torches;

    Player P;
    vector<Enemy> enemies;
    vector<Proj> projs;
    vector<Pickup> pickups;
    vector<Part> parts;
    vector<FText> texts;
    vector<Toast> toasts;
    vector<Chest> chests;
    vector<Zone> zones;

    int floorNo = 1, kills = 0, floorKills = 0, floorGoal = 8;
    string state = "title";   // title, class, diff, play, dialog, ach, win
    bool started = false, paused = false, shopOpen = false, gameOver = false;
    float banner = 0, shake = 0, hitmark = 0;
    string bannerText;

    // сложность: 0 лёгкий, 1 средний, 2 хард
    int diff = 1;
    const char* diffName[3] = {"ЛЁГКИЙ", "СРЕДНИЙ", "ХАРД"};

    // сюжет и разговоры
    vector<Line> dlg;
    size_t dlgI = 0;
    float dlgT = 0;
    int storyStep = 0;             // какой уже показан блок сюжета
    string npcName;
    string afterDialog = "play";   // куда перейти после диалога

    // достижения
    bool ach[10] = {false};
    bool achShown[10] = {false};
    int cubesGot = 0, chestsGot = 0, noHitFloor = true;
    float achPopup = 0;
    string achPopupName;

    // финал
    float winT = 0;

    // способности и баффы
    float abMax[4] = {4.0f, 5.0f, 7.0f, 15.0f};   // макс. кулдауны 4 способностей
    float buffT = 0;                               // остаток действия боевого клича
    int selCls = 0;                                // выбранный класс перед сложностью

    // сенсорное состояние
    bool mobile = false;
    bool joyActive = false, aimActive = false, attackHold = false;
    Vector2 joyOrigin{95, H - 105}, joyVec{0, 0}, aimOrigin{0, 0};

    void loadFont() {
        vector<int> chars;
        for (int i = 32; i < 1280; i++) chars.push_back(i);
        const char* paths[] = {
#ifdef _WIN32
            "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/tahoma.ttf",
#elif defined(__ANDROID__)
            "/system/fonts/Roboto-Regular.ttf", "/system/fonts/NotoSansCJK-Regular.ttc",
#else
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
#endif
        };
        for (const char* p : paths) {
            if (FileExists(p)) {
                font = LoadFontEx(p, 32, chars.data(), (int)chars.size());
                if (font.texture.id > 0) { hasFont = true; break; }
            }
        }
    }

    static Sound makeSound(float freq, float dur, float vol, int kind) {
        int n = (int)(22050 * dur);
        short* data = new short[n];
        for (int i = 0; i < n; i++) {
            float t = i / 22050.0f;
            float env = std::max(0.0f, 1.0f - t / dur);
            float v;
            if (kind == 1) v = (float)((rng() & 1) ? 1 : -1) * rndf(0.3f, 1.0f);
            else if (kind == 2) v = std::sin(2 * 3.14159f * freq * t) > 0 ? 1.0f : -1.0f;
            else v = std::sin(2 * 3.14159f * freq * (1.0f - 0.3f * t / dur) * t);
            data[i] = (short)(cl(v * env * vol, -1.0f, 1.0f) * 32767);
        }
        Wave w{};
        w.frameCount = n;
        w.sampleRate = 22050;
        w.channels = 1;
        w.data = data;
        Sound s = LoadSoundFromWave(w);
        delete[] data;
        return s;
    }

    void makeSounds() {
        sounds.push_back(makeSound(380, 0.10f, 0.18f, 2));  // 0 hit
        sounds.push_back(makeSound(880, 0.16f, 0.20f, 0));  // 1 crit
        sounds.push_back(makeSound(160, 0.07f, 0.14f, 1));  // 2 shoot
        sounds.push_back(makeSound(540, 0.20f, 0.18f, 0));  // 3 kill
        sounds.push_back(makeSound(95, 0.18f, 0.22f, 2));   // 4 hurt
        sounds.push_back(makeSound(720, 0.35f, 0.20f, 0));  // 5 level
        sounds.push_back(makeSound(1050, 0.18f, 0.16f, 0)); // 6 loot
        sounds.push_back(makeSound(240, 0.09f, 0.12f, 1));  // 7 dash
        sounds.push_back(makeSound(320, 0.30f, 0.20f, 0));  // 8 skill
    }

    void sfx(int i) { if (i >= 0 && i < (int)sounds.size()) PlaySound(sounds[i]); }

    void txt(const string& s, float x, float y, int size, Color c, bool center = false) {
        if (hasFont) {
            Vector2 m = MeasureTextEx(font, s.c_str(), size, 1);
            DrawTextEx(font, s.c_str(), Vector2{center ? x - m.x / 2 : x, y}, size, 1, c);
        } else {
            int m = MeasureText(s.c_str(), size);
            DrawText(s.c_str(), (int)(center ? x - m / 2 : x), (int)y, size, c);
        }
    }

    void partsAdd(float x, float y, Color c, int n = 7, float speed = 130) {
        n = std::min(n, 240 - (int)parts.size());
        for (int i = 0; i < n; i++) {
            float a = rndf(0, 6.283f), v = speed * rndf(0.3f, 1.0f);
            Part p;
            p.x = x; p.y = y;
            p.vx = std::cos(a) * v; p.vy = std::sin(a) * v;
            p.life = p.max = rndf(0.25f, 0.65f);
            p.col = c; p.size = rndi(2, 4);
            parts.push_back(p);
        }
    }

    void toast(const string& s, Color c = WH) {
        toasts.push_back({s, c, 3.0f});
        if (toasts.size() > 5) toasts.erase(toasts.begin());
    }

    void ftext(float x, float y, const string& s, Color c, int size = 15) {
        texts.push_back({x, y, 0.9f, s, c, size});
    }

    void bannerMsg(const string& s, Color c) {
        banner = 2.4f;
        bannerText = s;
        toast(s, c);
    }

    // ------------------------------------------------------ сюжет и разговоры
    void startDlg(const vector<Line>& lines, const string& npc, const string& after) {
        if (lines.empty()) return;
        dlg = lines; dlgI = 0; dlgT = 0;
        npcName = npc; afterDialog = after;
        state = "dialog";
    }

    // этажи 1..12, сюжет на ~20 минут: короткие разговоры перед этажом
    vector<Line> storyFor(int n) {
        switch (n) {
            case 1: return {{"ТЫ", "Где я? Стены... живые."},
                            {"ХРАНИТЕЛЬ", "Подземелье под башней. Ты упал сюда — и тебе повезло."},
                            {"ТЫ", "Повезло? Здесь темно и воняет плесенью."},
                            {"ХРАНИТЕЛЬ", "Повезло, потому что ты ещё дышишь. Внизу — сокровище."},
                            {"ТЫ", "Мне не до сокровищ. Мне надо выбраться."},
                            {"ХРАНИТЕЛЬ", "Наверх не ведёт ни одна лестница. Только вниз."}};
            case 2: return {{"ХРАНИТЕЛЬ", "Ты уже убил десяток тварей. Неплохо для первого часа."},
                            {"ТЫ", "Они сами лезли. Я лишь махал."},
                            {"ХРАНИТЕЛЬ", "Осторожнее: вторые волны бьют больнее."}};
            case 3: return {{"ХРАНИТЕЛЬ", "Здесь бродили искатели, как ты. Остались их кости."},
                            {"ТЫ", "Что у них забрали?"},
                            {"ХРАНИТЕЛЬ", "Всё. Даже имена."}};
            case 4: return {{"ХРАНИТЕЛЬ", "Четвёртый этаж. Дальше вход ограничен сундуками."},
                            {"ТЫ", "Сундуками?"},
                            {"ХРАНИТЕЛЬ", "Каждый третий ящик — ловушка. Но один из них даёт куб силы."}};
            case 5: return {{"БОСС", "ОСТАНОВИСЬ, ЖИВОЙ."},
                            {"ТЫ", "Ты кто?"},
                            {"БОСС", "СТРАЖ ПЯТОГО ЭТАЖА. МОЙ УДЕЛ — ДЕРЖАТЬ."},
                            {"ТЫ", "Тогда держи."}};
            case 6: return {{"ХРАНИТЕЛЬ", "Ты ранен. Зелья кончаются быстрее, чем золото."},
                            {"ТЫ", "Значит, буду без зелий."},
                            {"ХРАНИТЕЛЬ", "Храбро. И глупо."}};
            case 7: return {{"ХРАНИТЕЛЬ", "Слышал когда-нибудь про кубы?"},
                            {"ТЫ", "Нет."},
                            {"ХРАНИТЕЛЬ", "Шесть штук. Каждый даёт силу — и отнимает что-то другое."},
                            {"ТЫ", "Цена всегда есть. Понятно."}};
            case 8: return {{"ТЫ", "Я устал. Руки гудят."},
                            {"ХРАНИТЕЛЬ", "Двух боссов ты уже прошёл. Остались единицы."},
                            {"ТЫ", "Сколько внизу?"},
                            {"ХРАНИТЕЛЬ", "Один. И он не спит."}};
            case 9: return {{"ХРАНИТЕЛЬ", "Здесь закопаны те, кто дошёл до конца. Не добравшись."},
                            {"ТЫ", "Они сдались?"},
                            {"ХРАНИТЕЛЬ", "Они остановились. Это хуже."}};
            case 10: return {{"ТЫ", "Почти."},
                             {"ХРАНИТЕЛЬ", "Не «почти». Два этажа. И последний — не просто страж."},
                             {"ТЫ", "Кто он?"},
                             {"ХРАНИТЕЛЬ", "Хозяин башни. Тот, кто сюда скидывал."}};
            case 11: return {{"БОСС", "ТЫ ДОШЁЛ ДАЛЬШЕ ВСЕХ."},
                             {"ТЫ", "Значит, я не первый."},
                             {"БОСС", "ПЕРВЫЕ ЛЕЖАТ ВНИЗУ. ТЫ БУДЕШЬ ПОСЛЕДНИМ."},
                             {"ТЫ", "Нет. Я буду тем, кто выйдет."}};
            case 12: return {{"ХРАНИТЕЛЬ", "Последний этаж. Дальше — только выход."},
                             {"ТЫ", "Если я вернусь — кто здесь останется?"},
                             {"ХРАНИТЕЛЬ", "Никто. И в этом весь смысл."},
                             {"ТЫ", "Тогда закончим."}};
            default: return {};
        }
    }

    void unlockAch(int i) {
        if (i < 0 || i >= 10 || ach[i]) return;
        ach[i] = true;
        achPopup = 4.0f;
        achPopupName = ACHS[i].name;
        toast("АЧИВКА: " + string(ACHS[i].name), GD);
        sfx(5);
    }

    int achCount() {
        int n = 0;
        for (int i = 0; i < 10; i++) if (ach[i]) n++;
        return n;
    }

    void checkAch() {
        if (kills >= 10) unlockAch(0);
        if (kills >= 50) unlockAch(1);
        if (cubesGot >= 5) unlockAch(3);
        if (chestsGot >= 10) unlockAch(4);
        if (P.gold >= 500) unlockAch(5);
        if (P.level >= 5) unlockAch(6);
    }
    // ------------------------------------------------------ кубы-баффы
    void applyCube(int idx) {
        if (idx < 0 || idx >= 6) return;
        cubesGot++;
        switch (idx) {
            case 0: P.cDmg += 3; P.cArm -= 1; break;
            case 1: P.cSpd += 25; P.cDmg += 2; P.cHearts -= 4; break;
            case 2: P.cArm += 5; P.cSpd -= 15; break;
            case 3: P.cHearts += 3; P.cDmg -= 2; break;
            case 4: P.cCrit += 0.12f; P.cDmg += 1; P.cHearts -= 1; break;
            case 5: P.cCrit += 0.18f; P.cSpd += 10; P.cHearts -= 2; break;
        }
        P.recalc();
        P.hp = std::min(P.maxhp, P.hp + 10);
        toast(string(CUBES[idx].name) + ": " + CUBES[idx].good + " / " + CUBES[idx].bad, CUBES[idx].col);
        ftext(P.x, P.y - 34, CUBES[idx].good, CUBES[idx].col, 16);
        ftext(P.x, P.y - 52, CUBES[idx].bad, RD, 14);
        sfx(5);
        partsAdd(P.x, P.y, CUBES[idx].col, 26, 240);
        checkAch();
    }

    void reset(int cls) {
        P = Player();
        P.cls = cls;
        if (cls == 0) { P.clsName = "ВОИН"; P.bdmg = 8; P.barm = 4; P.bcrit = 0.06f; P.bspd = 205; }
        else if (cls == 1) { P.clsName = "ЛУЧНИК"; P.bdmg = 7; P.barm = 2; P.bcrit = 0.20f; P.bspd = 225; }
        else { P.clsName = "МАГ"; P.bdmg = 6; P.barm = 1; P.bcrit = 0.08f; P.bspd = 200; }
        P.recalc();
        P.hp = P.maxhp;
        P.mana = P.maxmana;
        enemies.clear(); projs.clear(); pickups.clear(); parts.clear();
        texts.clear(); toasts.clear(); chests.clear(); zones.clear();
        floorNo = 1; kills = 0; floorKills = 0;
        cubesGot = 0; chestsGot = 0; noHitFloor = true;
        storyStep = 1; dlg.clear(); dlgI = 0; dlgT = 0;
        banner = 0; shake = 0; hitmark = 0; achPopup = 0;
        for (int i = 0; i < 10; i++) { ach[i] = false; achShown[i] = false; }
        paused = shopOpen = gameOver = false;
        started = true;
        genFloor(1);
        spawnWave(1);
        vector<Line> s = storyFor(1);
        if (!s.empty()) startDlg(s, "ПОДЗЕМЕЛЬЕ", "play");
        else state = "play";
    }

    void genFloor(int n) {
        walls.clear(); torches.clear();
        std::mt19937 r((unsigned)(n * 7919 + 13));
        BeginTextureMode(bg);
        ClearBackground(FL);
        for (int i = 0; i < 1800; i++) {
            int x = r() % AW, y = r() % AH;
            DrawRectangle(x, y, 10 + (int)(r() % 3) * 6, 10 + (int)(r() % 2) * 6, FL2);
        }
        int step = 120;
        for (int gy = 1; gy < AH / step - 1; gy++) {
            for (int gx = 1; gx < AW / step - 1; gx++) {
                int cx = gx * step + step / 2, cy = gy * step + step / 2;
                if (dd(cx, cy, AW / 2, AH / 2) < 250) continue;
                if ((r() % 100) < 30) {
                    Rectangle b{(float)(cx - 30), (float)(cy - 30), 60, 60};
                    walls.push_back(b);
                    DrawRectangle((int)b.x + 3, (int)b.y + 4, 60, 60, BK);
                    DrawRectangle((int)b.x, (int)b.y, 60, 60, WA);
                    DrawRectangle((int)b.x + 4, (int)b.y + 4, 52, 8, WAH);
                    DrawRectangle((int)b.x + 4, (int)b.y + 48, 52, 8, mk(60, 54, 68));
                    if (r() % 100 < 22) torches.push_back({(float)cx, (float)(cy - 10)});
                }
            }
        }
        DrawRectangle(0, 0, AW, 8, mk(70, 62, 76));
        DrawRectangle(0, AH - 8, AW, 8, mk(70, 62, 76));
        DrawRectangle(0, 0, 8, AH, mk(70, 62, 76));
        DrawRectangle(AW - 8, 0, 8, AH, mk(70, 62, 76));
        EndTextureMode();

        // сундуки: 2-4 штуки на этаж, с шансами лута при открытии
        chests.clear();
        int cc = 2 + (int)(r() % 3);
        for (int i = 0; i < cc; i++) {
            for (int t = 0; t < 60; t++) {
                float x = rndf(90, AW - 90), y = rndf(90, AH - 90);
                if (blocked(x, y, 26, false)) continue;
                if (dd(x, y, AW / 2, AH / 2) < 200) continue;
                Chest c;
                c.x = x; c.y = y; c.anim = rndf(0, 6);
                // шанс редкости сундука
                float q = (float)rng() / (float)rng.max();
                c.tier = q > 0.90f ? 2 : (q > 0.68f ? 1 : 0);
                chests.push_back(c);
                break;
            }
        }
    }

    bool blocked(float x, float y, float rad, bool ignore) {
        if (x - rad < 8 || y - rad < 8 || x + rad > AW - 8 || y + rad > AH - 8) return true;
        if (ignore) return false;
        for (const Rectangle& b : walls) {
            float nx = cl(x, b.x, b.x + b.width), ny = cl(y, b.y, b.y + b.height);
            if ((x - nx) * (x - nx) + (y - ny) * (y - ny) < rad * rad) return true;
        }
        return false;
    }

    void moveEnt(float& x, float& y, float rad, float dx, float dy, bool ignore = false) {
        if (!blocked(x + dx, y, rad, ignore)) x += dx;
        if (!blocked(x, y + dy, rad, ignore)) y += dy;
    }

    Vector2 spawnPoint() {
        for (int i = 0; i < 40; i++) {
            float x = rndf(70, AW - 70), y = rndf(70, AH - 70);
            if (dd(x, y, P.x, P.y) > 330 && !blocked(x, y, 22, false)) return {x, y};
        }
        return {80, 80};
    }

    void spawnWave(int n) {
        int cnt = std::min(16, 3 + n * 2);
        // множители сложности
        float eHp = diff == 0 ? 0.75f : (diff == 2 ? 1.45f : 1.0f);
        float eDmg = diff == 0 ? 0.65f : (diff == 2 ? 1.40f : 1.0f);
        if (diff == 0) cnt = std::max(3, cnt - 2);
        if (diff == 2) cnt = std::min(20, cnt + 2);
        bool bossFloor = (n % 5 == 0);
        // цель достижима: убийств нужно меньше, чем спавнится (+1 за босса)
        floorGoal = std::max(4, cnt - 2) + (bossFloor ? 1 : 0);
        for (int i = 0; i < cnt; i++) {
            int kind = rndi(0, 3);
            Vector2 p = spawnPoint();
            Enemy e;
            e.kind = kind;
            e.x = p.x; e.y = p.y;
            float k = (1.0f + (n - 1) * 0.22f) * eHp;
            if (kind == 0) { e.maxhp = 20 * k; e.speed = 62; e.dmg = 5 * k * eDmg; e.r = 15; e.range = 0; e.col = GN; }
            else if (kind == 1) { e.maxhp = 16 * k; e.speed = 92; e.dmg = 5 * k * eDmg; e.r = 15; e.range = 260; e.col = mk(225, 225, 235); }
            else if (kind == 2) { e.maxhp = 42 * k; e.speed = 70; e.dmg = 9 * k * eDmg; e.r = 19; e.range = 0; e.col = mk(110, 175, 95); }
            else { e.maxhp = 22 * k; e.speed = 82; e.dmg = 7 * k * eDmg; e.r = 14; e.range = 300; e.col = PU; }
            e.hp = e.maxhp;
            e.anim = rndf(0, 6);
            e.cd = rndf(0.3f, 1.2f);
            e.gold = (int)(3 + n * 1.3f);
            e.xp = (int)(9 + n * 3);
            enemies.push_back(e);
        }
        if (n % 5 == 0) {
            Vector2 p = spawnPoint();
            Enemy e;
            e.kind = 4; e.boss = true;
            e.x = p.x; e.y = p.y;
            e.maxhp = (170 + n * 8) * (1.0f + n * 0.05f) * eHp;
            e.hp = e.maxhp; e.speed = 66; e.dmg = 15 * (1 + n * 0.22f) * eDmg;
            e.r = 30; e.range = 250; e.col = RD; e.gold = 40 + n * 4; e.xp = 60 + n * 12;
            e.abCd = 2.5f;
            static const char* bn[4] = {"СТРАЖ ПОДЗЕМЕЛЬЯ", "ГОРЕЦ", "ПАВШИЙ РЫЦАРЬ", "ХОЗЯИН БАШНИ"};
            e.bossName = bn[(n / 5 - 1) % 4];
            enemies.push_back(e);
            bannerMsg("БОСС: " + e.bossName, RD);
        } else {
            bannerMsg("ЭТАЖ " + std::to_string(n), GD);
        }
    }

    void hurtEnemy(Enemy& e, float dmg, bool crit, bool fire, float kx, float ky) {
        if (e.dead) return;
        dmg = std::max(1.0f, dmg);
        e.hp -= dmg;
        e.hit = 0.13f;
        e.kbx += kx * (crit ? 12 : 7);
        e.kby += ky * (crit ? 12 : 7);
        if (fire) e.burn = 3.0f;
        if (crit) sfx(1);
        ftext(e.x, e.y - e.r - 12, (crit ? "КРИТ " : "") + std::to_string((int)dmg), crit ? GD : WH, crit ? 17 : 14);
        partsAdd(e.x, e.y, crit ? GD : e.col, crit ? 9 : 5);
        if (e.hp <= 0) killEnemy(e);
    }

    void killEnemy(Enemy& e) {
        if (e.dead) return;
        e.dead = true;
        sfx(3);
        kills++; floorKills++;
        P.gold += e.gold;
        P.xp += e.xp;
        partsAdd(e.x, e.y, e.col, 18, 210);
        ftext(e.x, e.y - 30, "+" + std::to_string(e.xp) + " XP", CY, 13);
        pickups.push_back({false, e.x, e.y, 22, 0, 0, e.gold, Item()});
        float q = (float)rng() / (float)rng.max();
        if (q < 0.26f) pickups.push_back({false, e.x + 16, e.y, 22, 0, 1, 1, Item()});
        else if (q < 0.34f) pickups.push_back({false, e.x + 16, e.y, 22, 0, 2, 1, Item()});
        if ((float)rng() / (float)rng.max() < 0.20f || e.boss)
            pickups.push_back({false, e.x - 16, e.y, 22, 0, 3, 1, makeItem(floorNo)});
        if (e.boss) {
            unlockAch(2);
            pickups.push_back({false, e.x + 22, e.y, 40, 0, 4, rndi(0, 5), Item()});
            toast("БОСС ПАЛ — КУБ ВЫПАЛ", GD);
        }
        if (P.xp >= P.level * 100) levelUp();
    }

    void levelUp() {
        while (P.xp >= P.level * 100) {
            P.level++;
            P.recalc();
            P.hp = P.maxhp;
            P.mana = P.maxmana;
        }
        banner = 1.8f;
        bannerText = "УРОВЕНЬ " + std::to_string(P.level);
        toast("Новый уровень! +HP +урон", GN);
        sfx(5);
        partsAdd(P.x, P.y, GD, 24, 220);
    }

    void hurtPlayer(float dmg, float kx = 0, float ky = 0) {
        if (P.dead || gameOver || shopOpen || paused) return;
        dmg = std::max(1.0f, dmg * (1.0f - std::min(0.6f, P.armor * 0.035f)));
        P.hp -= dmg;
        P.hurt = 0.3f;
        noHitFloor = false;
        P.kbx += kx * 5;
        P.kby += ky * 5;
        shake = 6;
        sfx(4);
        ftext(P.x, P.y - 28, "-" + std::to_string((int)dmg), RD, 16);
        partsAdd(P.x, P.y, RD, 5);
        if (P.hp <= 0) { P.hp = 0; P.dead = true; gameOver = true; toast("ТЫ ПОГИБ", RD); }
    }

    void shoot(float x, float y, float ang, float speed, float dmg, bool friendly, Color c,
               bool fire, bool crit, int pierce = 0, float slowT = 0) {
        Proj p;
        p.x = x; p.y = y;
        p.vx = std::cos(ang) * speed; p.vy = std::sin(ang) * speed;
        p.dmg = dmg; p.friendly = friendly; p.col = c; p.fire = fire; p.crit = crit;
        p.pierce = pierce; p.slowT = slowT;
        p.r = fire ? 8 : 3;
        projs.push_back(p);
    }

    void attack() {
        if (P.atkCd > 0 || P.dead) return;
        P.atkCd = P.cls == 0 ? 0.34f : (P.cls == 1 ? 0.28f : 0.5f);
        bool crit = (float)rng() / (float)rng.max() < P.crit + (P.dash > 0 ? 0.4f : 0);
        float dmg = P.dmg * (crit ? 1.5f : 1.0f);
        if (P.cls == 2) {
            if (P.mana < 8) { ftext(P.x, P.y - 26, "НЕТ МАНЫ", BL, 12); return; }
            P.mana -= 8;
            sfx(2);
            shoot(P.x, P.y, P.face, 430, dmg, true, PU, true, crit);
            partsAdd(P.x + std::cos(P.face) * 20, P.y + std::sin(P.face) * 20, PU, 3, 80);
            return;
        }
        if (P.cls == 1) {
            sfx(2);
            shoot(P.x, P.y, P.face, 620, dmg, true, WH, false, crit);
            return;
        }
        sfx(0);
        bool hit = false;
        for (Enemy& e : enemies) {
            if (e.dead) continue;
            float d = dd(P.x, P.y, e.x, e.y);
            if (d > 62 + e.r) continue;
            float a = std::atan2(e.y - P.y, e.x - P.x);
            float diff = std::abs(std::fmod(a - P.face + 3.14159f, 6.28318f) - 3.14159f);
            if (diff < 1.2f) {
                hurtEnemy(e, dmg, crit, false, std::cos(a), std::sin(a));
                hit = true;
            }
        }
        if (hit) hitmark = 0.18f;
    }

    // ---------------------------------- способности: 4 прицельные, без телепорта
    // Целятся туда, куда смотрит игрок (P.face). Стоимость — стамина, у мага мана.
    void useAbility(int i) {
        if (i < 0 || i > 3 || P.dead || P.abCd[i] > 0) return;
        bool mage = (P.cls == 2);
        float cost[4] = {18, 22, 26, 0};
        if (cost[i] > 0) {
            if (mage) {
                if (P.mana < cost[i]) { ftext(P.x, P.y - 26, "НЕТ МАНЫ", BL, 12); return; }
                P.mana -= cost[i];
            } else {
                if (P.stam < cost[i]) { ftext(P.x, P.y - 26, "НЕТ СИЛЫ", GD, 12); return; }
                P.stam -= cost[i];
            }
        }
        P.abCd[i] = abMax[i];
        sfx(8);
        float a = P.face;

        if (i == 0) {
            // ВЕЕР: конус рубки перед собой, попадает по всем в угле
            float range = 150, half = 1.15f;
            bool any = false;
            for (Enemy& e : enemies) {
                if (e.dead) continue;
                float d = dd(P.x, P.y, e.x, e.y);
                if (d > range + e.r) continue;
                float ea = std::atan2(e.y - P.y, e.x - P.x);
                float df = std::abs(std::fmod(ea - a + 3.14159f, 6.28318f) - 3.14159f);
                if (df > half) continue;
                hurtEnemy(e, P.dmg * 1.7f, false, false, std::cos(ea), std::sin(ea));
                any = true;
            }
            for (int k = 0; k < 12; k++) {
                float sa = a + rndf(-half, half);
                float sd = rndf(30, range);
                partsAdd(P.x + std::cos(sa) * sd, P.y + std::sin(sa) * sd, WH, 1, 30);
            }
            if (any) hitmark = 0.2f;
            ftext(P.x, P.y - 34, "ВЕЕР", WH, 15);
        } else if (i == 1) {
            // ЗАЛП: три стрелы по курсору, пробивают по 2 врагов
            for (int k = -1; k <= 1; k++)
                shoot(P.x, P.y, a + k * 0.14f, 640, P.dmg * 1.15f, true, GD, false, true, 2, 0);
            sfx(2);
            ftext(P.x, P.y - 34, "ЗАЛП", GD, 15);
        } else if (i == 2) {
            // ГРАНАТА: снаряд по курсору, при попадании вешает замедление
            shoot(P.x, P.y, a, 460, P.dmg * 0.9f, true, CY, false, false, 0, 3.5f);
            sfx(2);
            ftext(P.x, P.y - 34, "ГРАНАТА", CY, 15);
        } else {
            // КЛИЧ: бафф силы на 6 сек + лечение
            P.buffDmg = 6;
            P.recalc();
            buffT = 6.0f;
            P.hp = std::min(P.maxhp, P.hp + P.maxhp * 0.12f);
            partsAdd(P.x, P.y, OR, 26, 220);
            ftext(P.x, P.y - 34, "КЛИЧ +6 СИЛЫ", OR, 16);
        }
    }

    void openChest(Chest& c) {
        if (c.opened) return;
        c.opened = true;
        chestsGot++;
        sfx(6);
        partsAdd(c.x, c.y, c.tier == 2 ? GD : (c.tier == 1 ? BL : GY), 18, 180);
        // таблица шансов по тиру сундука
        static const int tbl[3][5] = {
            {45, 25, 15, 10, 5},   // обычный:  золото, зелье, яблоко, предмет, куб
            {35, 25, 15, 15, 10},  // редкий
            {25, 20, 15, 25, 15},  // легендарный
        };
        int roll = rndi(0, 99), acc = 0, pick = 0;
        for (int k = 0; k < 5; k++) { acc += tbl[c.tier][k]; if (roll < acc) { pick = k; break; } }
        string tn = c.tier == 2 ? "ЛЕГЕНДАРНЫЙ" : (c.tier == 1 ? "РЕДКИЙ" : "ОБЫЧНЫЙ");
        if (pick == 0) {
            int g = (14 + floorNo * 5) * (c.tier + 1);
            P.gold += g;
            ftext(c.x, c.y - 26, "+" + std::to_string(g) + " золота", GD, 16);
        } else if (pick == 1) {
            pickups.push_back({false, c.x - 14, c.y, 25, 0, 1, 1, Item()});
            ftext(c.x, c.y - 26, "зелье", GN, 16);
        } else if (pick == 2) {
            pickups.push_back({false, c.x + 14, c.y, 25, 0, 2, 1, Item()});
            ftext(c.x, c.y - 26, "яблоко", GD, 16);
        } else if (pick == 3) {
            Item it = makeItem(floorNo + c.tier);
            pickups.push_back({false, c.x, c.y - 14, 25, 0, 3, 1, it});
            ftext(c.x, c.y - 26, it.name, it.col, 15);
        } else {
            int cube = rndi(0, 5);
            pickups.push_back({false, c.x, c.y - 14, 40, 0, 4, cube, Item()});
            ftext(c.x, c.y - 26, CUBES[cube].name, CUBES[cube].col, 15);
        }
        toast("Сундук [" + tn + "]", c.tier == 2 ? GD : (c.tier == 1 ? BL : GY));
        checkAch();
    }

    Chest* nearChest() {
        Chest* best = nullptr;
        float bd = 48;
        for (Chest& c : chests) {
            if (c.opened) continue;
            float d = dd(P.x, P.y, c.x, c.y);
            if (d < bd) { bd = d; best = &c; }
        }
        return best;
    }

    void usePotion() {
        if (P.potions > 0 && P.potionCd <= 0 && P.hp < P.maxhp) {
            P.potions--; P.potionCd = 2.0f;
            P.hp = std::min(P.maxhp, P.hp + 22);
            sfx(6); partsAdd(P.x, P.y, GN, 10);
        }
    }

    void useApple() {
        if (P.apples > 0 && P.potionCd <= 0) {
            P.apples--; P.potionCd = 3.0f;
            P.hp = std::min(P.maxhp, P.hp + 16);
            P.mana = P.maxmana;
            sfx(6); partsAdd(P.x, P.y, GD, 12);
        }
    }

    void equip(Item& it) {
        Item* cur = it.slot == 0 ? &P.weapon : (it.slot == 1 ? &P.armorItem : &P.ring);
        if (it.score > cur->score) {
            *cur = it;
            P.recalc();
            toast("Экипировано: " + it.name + " [" + it.rarity + "]", it.col);
            sfx(6);
        } else {
            P.gold += 8;
            toast("Продано: " + it.name + " (+8з)", GD);
        }
    }

    void shopBuy(int k) {
        int price[5] = {18, 35, 70, 70, 25};
        if (P.gold < price[k - 1]) { toast("Мало золота", RD); return; }
        P.gold -= price[k - 1];
        if (k == 1 && P.potions < 9) P.potions++;
        else if (k == 2) P.apples++;
        else if (k == 3) { P.weapon = makeItem(floorNo + 2, 0); P.recalc(); toast("Оружие: " + P.weapon.name, P.weapon.col); }
        else if (k == 4) { P.armorItem = makeItem(floorNo + 2, 1); P.recalc(); toast("Броня: " + P.armorItem.name, P.armorItem.col); }
        else if (k == 5) { P.hp = P.maxhp; P.mana = P.maxmana; }
        sfx(6);
    }

    void aimNearest() {
        Enemy* best = nullptr;
        float bd = 1e9;
        for (Enemy& e : enemies) {
            if (e.dead) continue;
            float d = dd(P.x, P.y, e.x, e.y);
            if (d < bd) { bd = d; best = &e; }
        }
        if (best) P.face = std::atan2(best->y - P.y, best->x - P.x);
    }

    void handleInput() {
        if (IsKeyPressed(KEY_F)) ToggleFullscreen();
        if (state == "title") {
            if (IsKeyPressed(KEY_ONE)) { selCls = 0; state = "class"; }
            if (IsKeyPressed(KEY_TWO)) { selCls = 1; state = "class"; }
            if (IsKeyPressed(KEY_THREE)) { selCls = 2; state = "class"; }
            if (IsKeyPressed(KEY_FOUR)) state = "ach";
            return;
        }
        if (state == "class") {
            if (IsKeyPressed(KEY_ONE)) { diff = 0; reset(selCls); }
            if (IsKeyPressed(KEY_TWO)) { diff = 1; reset(selCls); }
            if (IsKeyPressed(KEY_THREE)) { diff = 2; reset(selCls); }
            if (IsKeyPressed(KEY_ESCAPE)) state = "title";
            return;
        }
        if (state == "ach") {
            if (IsKeyPressed(KEY_ESCAPE) || IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_FOUR)) state = "title";
            return;
        }
        if (state == "win") {
            if (IsKeyPressed(KEY_ENTER) || IsKeyPressed(KEY_ESCAPE)) { state = "title"; started = false; }
            return;
        }
        if (state == "dialog") {
            if (IsKeyPressed(KEY_E) || IsKeyPressed(KEY_SPACE) || IsKeyPressed(KEY_ENTER) ||
                IsMouseButtonPressed(MOUSE_LEFT_BUTTON)) {
                dlgI++;
                dlgT = 0;
                if (dlgI >= dlg.size()) {
                    dlg.clear();
                    state = afterDialog;
                }
            }
            return;
        }
        if (gameOver) {
            if (IsKeyPressed(KEY_ENTER)) reset(P.cls);
            return;
        }
        if (IsKeyPressed(KEY_ESCAPE)) {
            if (shopOpen) shopOpen = false; else paused = !paused;
            return;
        }
        if (IsKeyPressed(KEY_B)) { shopOpen = !shopOpen; paused = false; return; }
        if (shopOpen) {
            if (IsKeyPressed(KEY_ONE)) shopBuy(1);
            if (IsKeyPressed(KEY_TWO)) shopBuy(2);
            if (IsKeyPressed(KEY_THREE)) shopBuy(3);
            if (IsKeyPressed(KEY_FOUR)) shopBuy(4);
            if (IsKeyPressed(KEY_FIVE)) shopBuy(5);
            return;
        }
        if (paused) return;
        if (mobile) {
            if (IsMouseButtonPressed(MOUSE_LEFT_BUTTON)) {
                Vector2 m{(float)GetMouseX(), (float)GetMouseY()};
                if (m.x < W * 0.45f && m.y > H * 0.4f) { joyActive = true; joyOrigin = m; joyVec = {0, 0}; }
                else { aimActive = true; aimOrigin = m; attackHold = true; aimNearest(); }
            }
            if (IsMouseButtonDown(MOUSE_LEFT_BUTTON)) {
                Vector2 m{(float)GetMouseX(), (float)GetMouseY()};
                if (joyActive) {
                    float dx = m.x - joyOrigin.x, dy = m.y - joyOrigin.y;
                    float d = std::hypot(dx, dy);
                    if (d > 50) { dx = dx * 50 / d; dy = dy * 50 / d; }
                    joyVec = {dx / 50, dy / 50};
                }
                if (aimActive) {
                    float dx = m.x - aimOrigin.x, dy = m.y - aimOrigin.y;
                    if (std::hypot(dx, dy) > 12) P.face = std::atan2(dy, dx);
                }
            }
            if (IsMouseButtonReleased(MOUSE_LEFT_BUTTON)) {
                joyActive = false; aimActive = false; attackHold = false; joyVec = {0, 0};
            }
            if (IsKeyPressed(KEY_SPACE) && P.dashCd <= 0) doDash();
            if (IsKeyPressed(KEY_ONE)) useAbility(0);
            if (IsKeyPressed(KEY_TWO)) useAbility(1);
            if (IsKeyPressed(KEY_THREE)) useAbility(2);
            if (IsKeyPressed(KEY_FOUR)) useAbility(3);
            if (IsKeyPressed(KEY_R)) usePotion();
            if (IsKeyPressed(KEY_E)) {
                Chest* c = nearChest();
                if (c) openChest(*c); else useApple();
            }
            if (IsMouseButtonPressed(MOUSE_RIGHT_BUTTON)) useAbility(0);
        } else {
            if (IsKeyPressed(KEY_SPACE) && P.dashCd <= 0) doDash();
            if (IsKeyPressed(KEY_ONE)) useAbility(0);
            if (IsKeyPressed(KEY_TWO)) useAbility(1);
            if (IsKeyPressed(KEY_THREE)) useAbility(2);
            if (IsKeyPressed(KEY_FOUR)) useAbility(3);
            if (IsKeyPressed(KEY_R)) usePotion();
            if (IsKeyPressed(KEY_E)) {
                Chest* c = nearChest();
                if (c) openChest(*c); else useApple();
            }
            float mx = (float)GetMouseX(), my = (float)GetMouseY();
            P.face = std::atan2(my - H / 2, mx - W / 2);
        }
    }

    void doDash() {
        P.dash = 0.22f;
        P.dashCd = 1.6f;
        sfx(7);
        partsAdd(P.x, P.y, CY, 8, 100);
    }

    void update(float dt) {
        banner = std::max(0.0f, banner - dt);
        shake = std::max(0.0f, shake - dt * 26);
        hitmark = std::max(0.0f, hitmark - dt);
        P.atkCd = std::max(0.0f, P.atkCd - dt);
        P.dashCd = std::max(0.0f, P.dashCd - dt);
        for (int i = 0; i < 4; i++) P.abCd[i] = std::max(0.0f, P.abCd[i] - dt);
        if (buffT > 0) {
            buffT -= dt;
            if (buffT <= 0) { P.buffDmg = 0; P.recalc(); ftext(P.x, P.y - 34, "клич кончился", GY, 13); }
        }
        P.potionCd = std::max(0.0f, P.potionCd - dt);
        P.dash = std::max(0.0f, P.dash - dt);
        P.hurt = std::max(0.0f, P.hurt - dt);
        P.stam = std::min(100.0f, P.stam + dt * 14);
        P.mana = std::min(P.maxmana, P.mana + dt * 3.5f);
        P.anim += dt;

        float vx = 0, vy = 0;
        if (mobile) { vx = joyVec.x; vy = joyVec.y; }
        else {
            if (IsKeyDown(KEY_W) || IsKeyDown(KEY_UP)) vy -= 1;
            if (IsKeyDown(KEY_S) || IsKeyDown(KEY_DOWN)) vy += 1;
            if (IsKeyDown(KEY_A) || IsKeyDown(KEY_LEFT)) vx -= 1;
            if (IsKeyDown(KEY_D) || IsKeyDown(KEY_RIGHT)) vx += 1;
            if (vx || vy) { float n = std::hypot(vx, vy); vx /= n; vy /= n; }
        }
        P.moving = vx != 0 || vy != 0;
        float sp = P.speed * (P.dash > 0 ? 2.6f : 1.0f);
        P.vx += (vx * sp - P.vx) * std::min(1.0f, dt * 14);
        P.vy += (vy * sp - P.vy) * std::min(1.0f, dt * 14);
        moveEnt(P.x, P.y, P.r, (P.vx + P.kbx) * dt, (P.vy + P.kby) * dt, P.dash > 0);
        P.kbx *= 0.86f; P.kby *= 0.86f;

        if (attackHold || (!mobile && IsMouseButtonDown(MOUSE_LEFT_BUTTON))) attack();

        for (Enemy& e : enemies) {
            if (e.dead) continue;
            e.anim += dt;
            e.cd -= dt;
            e.hit = std::max(0.0f, e.hit - dt);
            if (e.slow > 0) e.slow -= dt;
            if (e.burn > 0) {
                e.burn -= dt;
                e.hp -= 3 * dt;
                if ((float)rng() / (float)rng.max() < dt * 7) partsAdd(e.x, e.y, OR, 1, 40);
                if (e.hp <= 0) { killEnemy(e); continue; }
            }
            float dx = P.x - e.x, dy = P.y - e.y;
            float d = std::max(1.0f, std::hypot(dx, dy));
            float ux = dx / d, uy = dy / d;
            float ex = ux, ey = uy;
            float espeed = e.speed * (e.slow > 0 ? 0.45f : 1.0f);

            // --- боссовые паттерны: телеграф -> исполнение
            if (e.boss) {
                e.abCd -= dt;
                if (e.tell > 0) {
                    e.tell -= dt;
                    espeed = 0;  // во время телеграфа замирает
                    if (e.tell <= 0) {
                        e.tell = 0;
                        if (e.pattern == 0) {
                            // метеор: зона под игроком, через 0.9с взрыв
                            Zone z;
                            z.x = cl(P.x + rndf(-20, 20), 60, AW - 60);
                            z.y = cl(P.y + rndf(-20, 20), 60, AH - 60);
                            z.r = 75; z.life = 0.9f; z.kind = 0; z.col = OR;
                            zones.push_back(z);
                        } else if (e.pattern == 1) {
                            // веер снарядов
                            for (int k = -3; k <= 3; k++)
                                shoot(e.x, e.y, std::atan2(dy, dx) + k * 0.22f, 300, e.dmg * 0.8f,
                                      false, RD, false, false);
                        } else {
                            // рывок на игрока
                            e.charge = 0.55f;
                            e.chargeDmg = e.dmg * 1.4f;
                        }
                        sfx(2);
                        e.abCd = 4.5f;
                    }
                } else if (e.charge > 0) {
                    e.charge -= dt;
                    espeed = e.speed * 3.6f;
                    ex = ux; ey = uy;
                    if (d < e.r + P.r + 8) {
                        hurtPlayer(e.chargeDmg, ux, uy);
                        e.charge = 0;
                        e.abCd = 4.5f;
                    }
                    if ((float)rng() / (float)rng.max() < dt * 20) partsAdd(e.x, e.y, RD, 1, 60);
                } else if (e.abCd <= 0) {
                    e.pattern = rndi(0, 2);
                    e.tell = 0.75f;
                    ftext(e.x, e.y - e.r - 24, "!", GD, 26);
                }
            }

            if (e.range && !(e.boss && e.charge > 0)) {
                if (d < 190) { ex = -ux; ey = -uy; }
                else if (d < 300) { ex = -uy * 0.7f; ey = ux * 0.7f; }
            } else if (!(e.boss && (e.tell > 0 || e.charge > 0))) {
                ex = ux * 0.85f + (-uy) * std::sin(e.anim * 2 + e.r) * 0.25f;
                ey = uy * 0.85f + ux * std::sin(e.anim * 2 + e.r) * 0.25f;
            }
            moveEnt(e.x, e.y, e.r, (ex * espeed + e.kbx) * dt, (ey * espeed + e.kby) * dt);
            e.kbx *= 0.85f; e.kby *= 0.85f;
            if (e.cd <= 0) {
                if (e.range && d < e.range) {
                    e.cd = e.kind == 4 ? 0.85f : 1.55f;
                    Color c = e.kind == 3 ? PU : (e.boss ? RD : WH);
                    shoot(e.x, e.y, std::atan2(dy, dx) + rndf(-0.09f, 0.09f), 320, e.dmg, false,
                          c, e.kind == 3 || e.boss, false);
                } else if (!e.range && d < e.r + P.r + 12) {
                    e.cd = 1.0f;
                    hurtPlayer(e.dmg, ux, uy);
                }
            }
            for (Enemy& o : enemies) {
                if (&o == &e || o.dead) continue;
                float d2 = dd(e.x, e.y, o.x, o.y);
                if (d2 > 0 && d2 < e.r + o.r + 4) {
                    float f = (e.r + o.r + 4 - d2) * 0.4f;
                    moveEnt(e.x, e.y, e.r, (e.x - o.x) / d2 * f, (e.y - o.y) / d2 * f, true);
                }
            }
        }

        for (Proj& p : projs) {
            if (p.dead) continue;
            p.x += p.vx * dt; p.y += p.vy * dt; p.life -= dt;
            p.hitT = std::max(0.0f, p.hitT - dt);
            if (p.life <= 0 || blocked(p.x, p.y, p.r, false)) { p.dead = true; continue; }
            if (p.friendly) {
                for (Enemy& e : enemies) {
                    if (e.dead) continue;
                    if (dd(p.x, p.y, e.x, e.y) < e.r + p.r) {
                        float a = std::atan2(p.vy, p.vx);
                        hurtEnemy(e, p.dmg, p.crit, p.fire, std::cos(a), std::sin(a));
                        if (p.slowT > 0) {
                            e.slow = std::max(e.slow, p.slowT);
                            ftext(e.x, e.y - e.r - 16, "замедлен", CY, 13);
                            partsAdd(e.x, e.y, CY, 6, 90);
                        }
                        hitmark = 0.18f;
                        if (p.pierce > 0 && p.hitT <= 0) {
                            p.pierce--;
                            p.hitT = 0.12f;
                        } else {
                            p.dead = true;
                        }
                        break;
                    }
                }
            } else if (dd(p.x, p.y, P.x, P.y) < P.r + p.r) {
                hurtPlayer(p.dmg, p.vx / 400, p.vy / 400);
                p.dead = true;
            }
        }

        // зоны боссов: метеоры и шипы
        for (Zone& z : zones) {
            z.life -= dt;
            z.tick -= dt;
            if (z.kind == 0) {
                if (z.life <= 0) {
                    z.dead = true;
                    partsAdd(z.x, z.y, OR, 34, 300);
                    shake = std::max(shake, 7.0f);
                    sfx(4);
                    if (dd(P.x, P.y, z.x, z.y) < z.r + P.r) hurtPlayer(16 + floorNo * 1.5f);
                }
            } else if (z.kind == 1) {
                // шипы: урон каждые 0.6с, пока стоишь внутри
                if (dd(P.x, P.y, z.x, z.y) < z.r + P.r && z.tick <= 0) {
                    z.tick = 0.6f;
                    hurtPlayer(5 + floorNo * 0.6f);
                }
                if (z.life <= 0) z.dead = true;
            } else if (z.kind == 2) {
                // огненная волна: расходится
                z.r += 140 * dt;
                if (!z.hit && dd(P.x, P.y, z.x, z.y) < z.r + P.r) {
                    z.hit = true;
                    hurtPlayer(12 + floorNo);
                }
                if (z.life <= 0) z.dead = true;
            }
        }
        zones.erase(std::remove_if(zones.begin(), zones.end(), [](Zone& z) { return z.dead; }), zones.end());

        for (Part& p : parts) {
            p.x += p.vx * dt; p.y += p.vy * dt;
            p.vx *= 0.94f; p.vy *= 0.94f; p.life -= dt;
        }
        for (FText& t : texts) { t.y -= 32 * dt; t.life -= dt; }
        for (Pickup& pk : pickups) {
            pk.life -= dt; pk.anim += dt;
            if (dd(pk.x, pk.y, P.x, P.y) < 28) {
                if (pk.kind == 0) P.gold += pk.amount;
                else if (pk.kind == 1) P.potions++;
                else if (pk.kind == 2) P.apples++;
                else if (pk.kind == 3) equip(pk.item);
                else if (pk.kind == 4) applyCube(pk.amount);
                sfx(6);
                pk.dead = true;
            }
        }
        for (Toast& t : toasts) t.life -= dt;

        parts.erase(std::remove_if(parts.begin(), parts.end(), [](Part& p) { return p.life <= 0; }), parts.end());
        texts.erase(std::remove_if(texts.begin(), texts.end(), [](FText& t) { return t.life <= 0; }), texts.end());
        projs.erase(std::remove_if(projs.begin(), projs.end(), [](Proj& p) { return p.dead; }), projs.end());
        pickups.erase(std::remove_if(pickups.begin(), pickups.end(), [](Pickup& p) { return p.dead || p.life <= 0; }), pickups.end());
        toasts.erase(std::remove_if(toasts.begin(), toasts.end(), [](Toast& t) { return t.life <= 0; }), toasts.end());
        enemies.erase(std::remove_if(enemies.begin(), enemies.end(), [](Enemy& e) { return e.dead; }), enemies.end());

        if (floorKills >= floorGoal) {
            bool bossAlive = false;
            for (const Enemy& e : enemies) if (e.boss) bossAlive = true;
            if (!bossAlive) {
                if (noHitFloor) unlockAch(7);
                checkAch();
                if (floorNo >= 12) {
                    unlockAch(8);
                    if (diff == 2) unlockAch(9);
                    state = "win";
                    winT = 0;
                    return;
                }
                floorNo++; floorKills = 0;
                noHitFloor = true;
                P.hp = std::min(P.maxhp, P.hp + P.maxhp * 0.3f);
                P.mana = P.maxmana;
                enemies.clear(); projs.clear(); zones.clear();
                P.x = AW / 2; P.y = AH / 2;
                genFloor(floorNo);
                spawnWave(floorNo);
                vector<Line> s = storyFor(floorNo);
                if (!s.empty() && floorNo > storyStep) {
                    storyStep = floorNo;
                    startDlg(s, "ЭТАЖ " + std::to_string(floorNo), "play");
                }
            }
        }
        checkAch();
    }

    void drawShadow(float x, float y, float w) {
        DrawEllipse((int)x, (int)y + 9, w, 5, {22, 20, 26, 180});
    }

    void drawPlayer(float cx, float cy) {
        int x = (int)(P.x - cx), y = (int)(P.y - cy);
        int bob = P.moving ? (int)(std::sin(P.anim * 11) * 2) : 0;
        drawShadow(x, y, 16);
        if (P.dash > 0) {
            DrawCircle(x, y, 34, CA(CY, 40));
            DrawCircle(x, y, 22, CA(CY, 40));
        }
        Color ac = P.armorItem.col;
        DrawRectangle(x - 12, y - 8 + bob, 24, 22, mk(70, 55, 95));
        DrawRectangleLines(x - 11, y - 10 + bob, 22, 22, BK);
        DrawRectangle(x - 9, y - 8 + bob, 18, 18, ac);
        DrawRectangle(x - 7, y - 6 + bob, 14, 5, CA(WH, 90));
        DrawRectangleLines(x - 8, y - 18 + bob, 16, 12, BK);
        DrawRectangle(x - 6, y - 16 + bob, 12, 9, mk(225, 190, 155));
        DrawRectangle(x - 6, y - 17 + bob, 12, 4, mk(45, 40, 50));
        int gx = (int)(std::cos(P.face) * 2), gy = (int)(std::sin(P.face) * 1.5f);
        DrawRectangle(x - 4 + gx, y - 13 + gy + bob, 2, 2, BK);
        DrawRectangle(x + 2 + gx, y - 13 + gy + bob, 2, 2, BK);
        float ax = x + std::cos(P.face) * 17, ay = y + std::sin(P.face) * 17;
        if (P.cls == 2) {
            DrawLine((int)ax, (int)ay + 8, (int)ax, (int)ay - 12, mk(110, 80, 60));
            DrawCircle((int)ax, (int)ay - 13, 5, PU);
        } else if (P.cls == 1) {
            DrawLine((int)(ax - std::cos(P.face) * 8), (int)(ay - std::sin(P.face) * 8),
                     (int)(ax + std::cos(P.face) * 10), (int)(ay + std::sin(P.face) * 10), mk(150, 120, 90));
        } else {
            DrawLine((int)ax, (int)ay, (int)(ax + std::cos(P.face) * 20), (int)(ay + std::sin(P.face) * 20), P.weapon.col);
        }
        if (P.hurt > 0) DrawCircle(x, y, 26, CA(RD, 60));
    }

    void drawEnemy(Enemy& e, float cx, float cy) {
        int x = (int)(e.x - cx), y = (int)(e.y - cy);
        int bob = (int)(std::sin(e.anim * 6) * 2);
        Color col = e.hit > 0 ? WH : e.col;
        int r = (int)e.r;
        drawShadow(x, y, r);
        if (e.boss) { DrawCircle(x, y, 55, CA(RD, 35)); DrawCircle(x, y, 35, CA(RD, 35)); }
        if (e.kind == 0) {
            int sq = ((int)(e.anim * 6) % 2) ? -1 : 2;
            DrawEllipse(x, y + bob, r, r - sq, CA(BK, 200));
            DrawEllipse(x, y + bob, r - 1, r - 1 - sq, col);
            DrawEllipse(x - 3, y - r + 4 + bob, 4, 2, mk(180, 255, 190));
            DrawRectangle(x - 6, y - 2 + bob, 3, 4, BK);
            DrawRectangle(x + 3, y - 2 + bob, 3, 4, BK);
        } else if (e.kind == 1) {
            DrawRectangleLines(x - 9, y - 12 + bob, 18, 24, BK);
            DrawRectangle(x - 7, y - 10 + bob, 14, 20, col);
            for (int i = 0; i < 3; i++) DrawRectangle(x - 5, y - 6 + i * 5 + bob, 10, 2, mk(120, 120, 130));
            DrawRectangle(x - 7, y - 19 + bob, 14, 11, col);
            DrawRectangle(x - 5, y - 15 + bob, 3, 3, BK);
            DrawRectangle(x + 2, y - 15 + bob, 3, 3, BK);
            DrawLine(x + 9, y - 8 + bob, x + 15, y + 10 + bob, mk(150, 110, 80));
        } else if (e.kind == 3) {
            DrawCircle(x, y, 28, CA(PU, 35));
            DrawTriangle({(float)x, (float)(y - 18 + bob)}, {(float)(x + 12), (float)(y + 13 + bob)},
                         {(float)(x - 12), (float)(y + 13 + bob)}, col);
            DrawRectangle(x - 5, y - 13 + bob, 10, 6, mk(35, 25, 45));
            DrawLine(x + 10, y + 10 + bob, x + 13, y - 12 + bob, mk(110, 80, 60));
            DrawCircle(x + 13, y - 13 + bob, 4, CY);
        } else {
            int w = e.boss ? 26 : 20;
            DrawRectangleLines(x - w / 2, y - w / 2 + bob, w, w, BK);
            DrawRectangle(x - w / 2 + 2, y - w / 2 + 2 + bob, w - 4, w - 4, col);
            DrawRectangle(x - w / 2 + 4, y + 2 + bob, w - 8, w / 2 - 6, mk(std::max(0, col.r - 40), std::max(0, col.g - 40), std::max(0, col.b - 40)));
            DrawRectangle(x - 7, y - 7 + bob, 4, 4, mk(240, 220, 180));
            DrawRectangle(x + 3, y - 7 + bob, 4, 4, mk(240, 220, 180));
            if (e.boss) {
                DrawTriangle({(float)(x - 12), (float)(y - 12)}, {(float)(x - 18), (float)(y - 26)}, {(float)(x - 5), (float)(y - 14)}, GD);
                DrawTriangle({(float)(x + 12), (float)(y - 12)}, {(float)(x + 18), (float)(y - 26)}, {(float)(x + 5), (float)(y - 14)}, GD);
                DrawRectangle(x + 13, y - 4 + bob, 24, 7, mk(90, 60, 55));
            }
        }
        if (e.hp < e.maxhp) {
            DrawRectangle(x - r, y - r - 11, r * 2, 4, BK);
            DrawRectangle(x - r, y - r - 11, (int)(r * 2 * cl(e.hp / e.maxhp, 0, 1)), 4, RD);
        }
    }

    void bar(float x, float y, float w, float h, float v, float m, Color c, const string& label = "") {
        DrawRectangle((int)x - 2, (int)y - 2, (int)w + 4, (int)h + 4, BK);
        DrawRectangle((int)x, (int)y, (int)w, (int)h, mk(48, 44, 54));
        DrawRectangle((int)x, (int)y, (int)(w * cl(v / m, 0, 1)), (int)h, c);
        if (!label.empty()) txt(label, x + 5, y - 1, 11, WH);
    }

    void drawHeart(int x, int y, float fill, float size) {
        // fill 0..1 — целое/половинчатое сердце
        Color c = fill >= 1.0f ? RD : (fill > 0.0f ? mk(150, 55, 60) : mk(58, 40, 46));
        float fx = (float)x, fy = (float)y;
        DrawCircle(x - (int)(size * 0.35f), y - (int)(size * 0.25f), size * 0.42f, c);
        DrawCircle(x + (int)(size * 0.35f), y - (int)(size * 0.25f), size * 0.42f, c);
        DrawTriangle({fx - size * 0.78f, fy}, {fx + size * 0.78f, fy}, {fx, fy + size * 0.85f}, c);
        if (fill > 0.0f && fill < 1.0f) {
            // половинка: правая часть тёмная
            DrawCircle(x + (int)(size * 0.35f), y - (int)(size * 0.25f), size * 0.42f, mk(58, 40, 46));
            DrawTriangle({fx, fy - size * 0.05f}, {fx + size * 0.78f, fy}, {fx, fy + size * 0.85f}, mk(58, 40, 46));
        }
    }

    void drawHUD() {
        // 10 сердец
        float per = 10.0f;
        for (int i = 0; i < P.hearts; i++) {
            float fill = cl((P.hp - i * per) / per, 0, 1);
            drawHeart(22 + i * 24, 20, fill, 16);
        }
        txt(std::to_string((int)P.hp) + "/" + std::to_string((int)P.maxhp), 12, 34, 12, WH);
        bar(12, 50, 210, 10, P.mana, P.maxmana, BL);
        bar(12, 64, 210, 8, P.stam, 100, GD);
        int need = P.level * 100;
        bar(12, 78, 210, 8, P.xp % need, need, GN, "LVL " + std::to_string(P.level));

        txt("ЭТАЖ " + std::to_string(floorNo), W / 2, 10, 20, GD, true);
        txt("УБИЙСТВ " + std::to_string(kills) + "   ЗОЛОТО " + std::to_string(P.gold), W / 2, 34, 14, WH, true);
        txt("ЦЕЛЬ ЭТАЖА: " + std::to_string(std::min(floorKills, floorGoal)) + "/" + std::to_string(floorGoal), W / 2, 54, 13, CY, true);
        txt(P.clsName, W - 14, 12, 16, GD);

        int mw = 150, mh = 105, mx = W - mw - 12, my = 76;
        DrawRectangle(mx - 2, my - 2, mw + 4, mh + 4, BK);
        DrawRectangle(mx, my, mw, mh, mk(28, 26, 34));
        float sx = (float)mw / AW, sy = (float)mh / AH;
        for (const Rectangle& b : walls)
            DrawRectangle((int)(mx + b.x * sx), (int)(my + b.y * sy), std::max(2, (int)(b.width * sx)), std::max(2, (int)(b.height * sy)), mk(90, 84, 100));
        for (const Enemy& e : enemies)
            if (!e.dead) DrawRectangle((int)(mx + e.x * sx - 2), (int)(my + e.y * sy - 2), 4, 4, e.boss ? OR : RD);
        DrawRectangle((int)(mx + P.x * sx - 2), (int)(my + P.y * sy - 2), 4, 4, GN);

        int bw = 62, bx = W / 2 - bw * 2 - 40, by = H - 68;
        string labs[4] = {"ВЕЕР", "ЗАЛП", "ГРАНАТА", "КЛИЧ"};
        string keys[4] = {"1", "2", "3", "4"};
        Color cs[4] = {WH, GD, CY, OR};
        string costs[4] = {"18ст", "22ст", "26ст", "беспл"};
        for (int i = 0; i < 4; i++) {
            int x = bx + i * bw;
            DrawRectangleLines(x - 2, by - 2, bw + 4, bw + 4, BK);
            DrawRectangle(x, by, bw, bw, mk(56, 52, 64));
            DrawRectangle(x + 6, by + 8, bw - 12, bw - 12, cs[i]);
            DrawRectangle(x + 8, by + 10, bw - 16, bw - 16, mk(30, 28, 36));
            txt(keys[i], x + bw / 2, by + 18, 20, WH, true);
            txt(labs[i], x + bw / 2, by + 42, 10, WH, true);
            txt(costs[i], x + bw / 2, by + 54, 9, GY, true);
            if (P.abCd[i] > 0) {
                float f = cl(P.abCd[i] / abMax[i], 0, 1);
                DrawRectangle(x, by, bw, (int)(bw * f), CA(BK, 200));
                txt(std::to_string((int)(P.abCd[i] * 10) / 10.0f), x + bw / 2, by + 22, 16, CY, true);
            }
        }
        // зелье / яблоко / рывок
        txt("R  ЗЕЛЬЕ x" + std::to_string(P.potions), bx + bw * 4 + 14, by + 8, 13, GN);
        txt("E  ЯБЛОКО x" + std::to_string(P.apples), bx + bw * 4 + 14, by + 26, 13, GD);
        txt("SPACE  РЫВОК", bx + bw * 4 + 14, by + 44, 13, CY);
        if (P.dashCd > 0) txt(std::to_string((int)(P.dashCd * 10) / 10.0f), bx + bw * 4 + 130, by + 44, 13, GY);
        if (buffT > 0) txt("КЛИЧ " + std::to_string((int)buffT) + "с", W / 2, by - 20, 14, OR, true);

        txt("ЭКИПИРОВКА", 12, 96, 12, GY);
        txt(P.weapon.name, 12, 113, 12, P.weapon.col);
        txt(P.armorItem.name, 12, 128, 12, P.armorItem.col);
        txt(P.ring.name, 12, 143, 12, P.ring.col);

        for (size_t i = 0; i < toasts.size(); i++) {
            float a = cl(toasts[i].life, 0, 1);
            Color tc = toasts[i].col;
            txt(toasts[i].s, 12, H - 130 - (int)i * 18, 13, CA(tc, a));
        }

        int cx = W / 2, cy = H / 2;
        DrawLine(cx - 13, cy, cx - 5, cy, WH);
        DrawLine(cx + 5, cy, cx + 13, cy, WH);
        DrawLine(cx, cy - 13, cx, cy - 5, WH);
        DrawLine(cx, cy + 5, cx, cy + 13, WH);
        if (hitmark > 0) {
            DrawLine(cx - 8, cy - 8, cx - 3, cy - 3, RD);
            DrawLine(cx + 8, cy + 8, cx + 3, cy + 3, RD);
        }
        if (P.dashCd > 0) {
            DrawRectangle(cx - 28, cy + 24, 56, 4, BK);
            DrawRectangle(cx - 28, cy + 24, (int)(56 * (1 - P.dashCd / 1.6f)), 4, CY);
        }
        if (banner > 0) {
            float a = cl(banner, 0, 1);
            txt(bannerText, W / 2, 110, 38, {(unsigned char)255, (unsigned char)(210 * a), (unsigned char)(90 * a), 255}, true);
        }
    }

    void drawTouch() {
        if (!mobile) return;
        Vector2 o = joyActive ? joyOrigin : Vector2{95, (float)(H - 105)};
        DrawCircleLines((int)o.x, (int)o.y, 50, mk(150, 150, 165));
        DrawCircle((int)(o.x + joyVec.x * 32), (int)(o.y + joyVec.y * 32), 20, mk(150, 150, 165));
        float r[5][4] = {
            {W - 250.f, H - 74.f, 58, 58}, {W - 182.f, H - 74.f, 58, 58},
            {W - 114.f, H - 74.f, 58, 58}, {W - 46.f, H - 74.f, 58, 58}, {12, H - 62.f, 66, 44},
        };
        string names[5] = {"РЫВОК", "НАВЫК", "ЗЕЛЬЕ", "ЯБЛ", "МАГ"};
        Color cols[5] = {CY, PU, GN, GD, WH};
        for (int i = 0; i < 5; i++) {
            DrawRectangle((int)r[i][0] - 2, (int)r[i][1] - 2, (int)r[i][2] + 4, (int)r[i][3] + 4, BK);
            DrawRectangle((int)r[i][0], (int)r[i][1], (int)r[i][2], (int)r[i][3], mk(55, 52, 64));
            DrawRectangle((int)r[i][0] + 4, (int)r[i][1] + 4, (int)r[i][2] - 8, (int)r[i][3] - 8, cols[i]);
            DrawRectangle((int)r[i][0] + 6, (int)r[i][1] + 6, (int)r[i][2] - 12, (int)r[i][3] - 12, mk(32, 30, 38));
            txt(names[i], r[i][0] + r[i][2] / 2, r[i][1] + r[i][3] / 2 - 7, 10, WH, true);
        }
        DrawCircle(W - 215, H - 160, 42, BK);
        DrawCircle(W - 215, H - 160, 38, mk(150, 50, 50));
        txt("АТАКА", W - 215, H - 168, 13, WH, true);
    }

    void draw() {
        BeginDrawing();
        ClearBackground(BK);
        if (state == "title") {
            txt("PARKOURRUNNER RPG", W / 2, 70, 44, GD, true);
            txt("C++ · подземелье · 3 класса · сюжет на 20 минут", W / 2, 125, 15, GY, true);
            txt("Выбери класс:", W / 2, 185, 22, WH, true);
            string cn[3] = {"1  ВОИН", "2  ЛУЧНИК", "3  МАГ"};
            string cd[3] = {"много HP, меч, урон вокруг", "стрелы, криты, быстрый бег", "огненные шары, много маны"};
            Color cc[3] = {RD, GN, PU};
            for (int i = 0; i < 3; i++) {
                txt(cn[i], W / 2 - 250, 230 + i * 48, 22, cc[i]);
                txt(cd[i], W / 2 - 110, 235 + i * 48, 14, WH);
            }
            txt("4  — ДОСТИЖЕНИЯ (" + std::to_string(achCount()) + "/10)", W / 2, 388, 18, CY, true);
            txt("WASD — ходьба · ЛКМ — атака · Space — рывок", W / 2, 434, 14, CY, true);
            txt("1-4 — прицельные способности · R — зелье · E — яблоко/сундук", W / 2, 458, 13, CY, true);
            txt("B — магазин · F — фуллскрин", W / 2, 480, 13, CY, true);
            EndDrawing();
            return;
        }
        if (state == "class") {
            txt("СЛОЖНОСТЬ", W / 2, 90, 40, GD, true);
            txt("класс: " + string(selCls == 0 ? "ВОИН" : (selCls == 1 ? "ЛУЧНИК" : "МАГ")), W / 2, 145, 18, GY, true);
            string dn[3] = {"1  ЛЁГКИЙ", "2  СРЕДНИЙ", "3  ХАРД"};
            string dd_[3] = {"враги слабее (x0.75 HP, x0.65 урона), меньше врагов",
                             "как задумано — сбалансированно",
                             "враги злее (x1.45 HP, x1.4 урона), больше врагов"};
            Color dc[3] = {GN, GD, RD};
            for (int i = 0; i < 3; i++) {
                txt(dn[i], W / 2 - 250, 220 + i * 62, 24, dc[i]);
                txt(dd_[i], W / 2 - 100, 226 + i * 62, 14, WH);
            }
            txt("Esc — назад", W / 2, 470, 16, GY, true);
            EndDrawing();
            return;
        }
        if (state == "ach") {
            txt("ДОСТИЖЕНИЯ", W / 2, 46, 40, GD, true);
            for (int i = 0; i < 10; i++) {
                int col = i / 5, row = i % 5;
                int x = W / 2 - 340 + col * 350, y = 120 + row * 62;
                Color c = ach[i] ? GD : GY;
                DrawRectangle(x - 8, y - 6, 330, 52, mk(28, 26, 34));
                DrawRectangleLines(x - 8, y - 6, 330, 52, ach[i] ? GD : mk(55, 52, 64));
                txt(ach[i] ? "[X]" : "[ ]", x, y + 2, 16, c);
                txt(ACHS[i].name, x + 44, y, 16, c);
                txt(ACHS[i].desc, x + 44, y + 22, 12, GY);
            }
            txt("Esc / Enter — назад", W / 2, 470, 16, GY, true);
            EndDrawing();
            return;
        }
        if (state == "win") {
            winT += GetFrameTime();
            ClearBackground(BK);
            txt("БАШНЯ ПОКОРЕНА", W / 2, 110, 46, GD, true);
            txt("Ты вышел. Хранителю нечего тебе сказать.", W / 2, 175, 18, WH, true);
            txt("Этажей пройдено: 12   ·   убийств: " + std::to_string(kills) +
                "   ·   уровень: " + std::to_string(P.level), W / 2, 235, 17, CY, true);
            txt("Сундуков: " + std::to_string(chestsGot) + "   ·   кубов: " + std::to_string(cubesGot) +
                "   ·   ачивок: " + std::to_string(achCount()) + "/10", W / 2, 265, 17, CY, true);
            txt("Режим: " + string(diffName[diff]) + "   ·   класс: " + P.clsName, W / 2, 295, 17, GY, true);
            if (winT > 1.0f && (int)(winT * 2) % 2 == 0)
                txt("Enter — в меню", W / 2, 400, 22, WH, true);
            EndDrawing();
            return;
        }

        float camx = cl(P.x - W / 2, 0, AW - W), camy = cl(P.y - H / 2, 0, AH - H);
        if (shake > 0) { camx += rndf(-shake, shake); camy += rndf(-shake, shake); }
        camx = cl(camx, 0, AW - W); camy = cl(camy, 0, AH - H);
        DrawTextureRec(bg.texture, Rectangle{camx, camy, (float)W, (float)H}, Vector2{0, 0}, WH);

        for (const Vector2& t : torches) {
            int x = (int)(t.x - camx), y = (int)(t.y - camy);
            if (x > -60 && x < W + 60 && y > -60 && y < H + 60) {
                DrawCircle(x, y, 30, CA(OR, 35));
                DrawCircle(x, y, 18, CA(GD, 45));
                DrawRectangle(x - 3, y, 6, 12, mk(120, 80, 45));
                DrawCircle(x, y - 3, 4 + (int)(std::sin(P.anim * 8 + t.x) * 2), GD);
            }
        }
        for (const Pickup& pk : pickups) {
            int x = (int)(pk.x - camx), y = (int)(pk.y - camy);
            Color c = pk.kind == 0 ? GD : (pk.kind == 1 ? GN : (pk.kind == 2 ? RD :
                     (pk.kind == 4 ? CUBES[clampi(pk.amount, 0, 5)].col : pk.item.col)));
            float b = 1 + 0.18f * std::sin(pk.anim * 5);
            DrawCircle(x, y, 20, CA(c, 40));
            DrawRectangle((int)(x - 6 * b), (int)(y - 6 * b), (int)(12 * b), (int)(12 * b), c);
            DrawRectangle((int)(x - 4 * b), (int)(y - 4 * b), (int)(8 * b), (int)(8 * b), mk(35, 30, 40));
            string lab = pk.kind == 0 ? "$" : (pk.kind == 1 ? "+" : (pk.kind == 2 ? "Я" :
                         (pk.kind == 4 ? "К" : "★")));
            txt(lab, x, y - 18, 12, c, true);
            if (pk.kind == 4) txt(CUBES[clampi(pk.amount, 0, 5)].name, x, y - 32, 10, c, true);
        }

        // зоны боссов
        for (const Zone& z : zones) {
            int x = (int)(z.x - camx), y = (int)(z.y - camy);
            if (z.kind == 0) {
                float f = cl(1.0f - z.life / 0.9f, 0, 1);
                DrawCircleLines(x, y, (int)z.r, CA(OR, 120));
                DrawCircle(x, y, (int)(z.r * f), CA(OR, 60));
                DrawCircleLines(x, y, (int)(z.r * f), WH);
            } else if (z.kind == 1) {
                DrawCircle(x, y, (int)z.r, CA(GY, 45));
                for (int i = 0; i < 8; i++) {
                    float a = i * 0.785f;
                    int sx = x + (int)(std::cos(a) * z.r * 0.6f), sy = y + (int)(std::sin(a) * z.r * 0.6f);
                    DrawTriangle({(float)sx - 5, (float)sy + 5}, {(float)sx + 5, (float)sy + 5},
                                 {(float)sx, (float)sy - 8}, mk(170, 172, 182));
                }
            } else {
                DrawCircleLines(x, y, (int)z.r, CA(OR, 160));
                DrawCircle(x, y, (int)z.r, CA(OR, 35));
            }
        }

        // сундуки
        for (const Chest& c : chests) {
            int x = (int)(c.x - camx), y = (int)(c.y - camy);
            if (x < -50 || x > W + 50 || y < -50 || y > H + 50) continue;
            Color tc = c.tier == 2 ? GD : (c.tier == 1 ? BL : mk(150, 110, 70));
            DrawRectangle(x - 16, y - 4, 32, 20, BK);
            DrawRectangle(x - 14, y - 2, 28, 16, c.opened ? mk(70, 60, 50) : tc);
            DrawRectangle(x - 14, y - 12, 28, 12, c.opened ? mk(55, 48, 42) : tc);
            DrawRectangleLines(x - 16, y - 14, 32, 32, BK);
            if (!c.opened) {
                DrawRectangle(x - 3, y - 6, 6, 8, GD);
                if (dd(P.x, P.y, c.x, c.y) < 48) {
                    txt("E", x, y - 34, 16, GD, true);
                    txt("сундук", x, y - 50, 11, WH, true);
                }
            }
            float glow = 0.5f + 0.5f * std::sin(P.anim * 3 + c.x);
            if (!c.opened && c.tier > 0)
                DrawCircle(x, y, 24, CA(tc, (unsigned char)(28 * glow)));
        }
        for (Enemy& e : enemies) if (!e.dead) drawEnemy(e, camx, camy);
        for (const Proj& p : projs) {
            int x = (int)(p.x - camx), y = (int)(p.y - camy);
            if (p.fire) { DrawCircle(x, y, 15, CA(p.col, 50)); DrawCircle(x, y, 8, CA(p.col, 70)); }
            DrawCircle(x, y, p.r, p.col);
        }
        drawPlayer(camx, camy);
        for (const Part& p : parts)
            DrawRectangle((int)(p.x - camx), (int)(p.y - camy), p.size, p.size, CA(p.col, cl(p.life / p.max, 0, 1)));
        for (const FText& t : texts)
            txt(t.s, t.x - camx, t.y - camy, t.size, CA(t.col, cl(t.life / 0.9f, 0, 1)), true);

        drawHUD();
        drawTouch();

        if (shopOpen) {
            DrawRectangle(0, 0, W, H, CA(BK, 215));
            txt("МАГАЗИН", W / 2, 100, 40, GD, true);
            txt("Золото: " + std::to_string(P.gold), W / 2, 150, 20, WH, true);
            string it[5] = {"1  Зелье лечения — 18з", "2  Золотое яблоко — 35з", "3  Лучшее оружие — 70з",
                            "4  Лучшая броня — 70з", "5  Полное лечение — 25з"};
            for (int i = 0; i < 5; i++) txt(it[i], W / 2 - 160, 210 + i * 46, 18, GN);
            txt("B / Esc — закрыть", W / 2, 480, 16, WH, true);
        }
        if (paused && !shopOpen) {
            DrawRectangle(0, 0, W, H, CA(BK, 170));
            txt("ПАУЗА", W / 2, H / 2 - 30, 44, WH, true);
            txt("Esc — продолжить", W / 2, H / 2 + 25, 18, GD, true);
        }
        if (gameOver) {
            DrawRectangle(0, 0, W, H, CA(BK, 210));
            txt("ТЫ ПОГИБ", W / 2, 120, 50, RD, true);
            txt("Этаж " + std::to_string(floorNo) + " · убийств " + std::to_string(kills) + " · уровень " + std::to_string(P.level),
                W / 2, 195, 20, WH, true);
            txt("Режим: " + string(diffName[diff]), W / 2, 228, 16, GY, true);
            txt("Enter — новая игра", W / 2, 270, 22, GD, true);
        }

        // диалог: портрет-плашка снизу, текст печатается по буквам
        if (state == "dialog" && dlgI < dlg.size()) {
            dlgT += GetFrameTime();
            int bx = 60, by = H - 150, bw2 = W - 120, bh2 = 118;
            DrawRectangle(bx - 4, by - 4, bw2 + 8, bh2 + 8, BK);
            DrawRectangle(bx, by, bw2, bh2, mk(22, 20, 28));
            DrawRectangleLines(bx, by, bw2, bh2, GD);
            // кто говорит
            Color wc = dlg[dlgI].who == "ТЫ" ? CY : (dlg[dlgI].who == "БОСС" ? RD : GD);
            DrawRectangle(bx + 10, by + 10, 150, 30, mk(35, 32, 42));
            txt(dlg[dlgI].who, bx + 20, by + 16, 16, wc);
            // текст по буквам
            size_t nchars = (size_t)(dlgT * 42);
            string shown = dlg[dlgI].s.substr(0, std::min(nchars, dlg[dlgI].s.size()));
            txt(shown, bx + 175, by + 16, 17, WH);
            bool fully = nchars >= dlg[dlgI].s.size();
            if (fully) {
                bool blink = (int)(GetTime() * 2) % 2 == 0;
                if (blink) txt("E / Пробел / клик — дальше", bx + bw2 - 260, by + bh2 - 26, 13, GY);
                txt(std::to_string(dlgI + 1) + "/" + std::to_string(dlg.size()), bx + bw2 - 50, by + 10, 13, GY);
            }
        }

        // попап ачивки
        if (achPopup > 0) {
            achPopup -= GetFrameTime();
            float a = cl(achPopup, 0, 1);
            int pw = 340, px = W - pw - 14, py = 14;
            DrawRectangle(px, py, pw, 54, CA(mk(40, 34, 20), (unsigned char)(230 * a)));
            DrawRectangleLines(px, py, pw, 54, CA(GD, (unsigned char)(255 * a)));
            txt("ДОСТИЖЕНИЕ!", px + 14, py + 8, 13, CA(GD, (unsigned char)(255 * a)));
            txt(achPopupName, px + 14, py + 26, 17, CA(WH, (unsigned char)(255 * a)));
        }
        EndDrawing();
    }
};

int main() {
    Game game;
    game.run();
    return 0;
}
