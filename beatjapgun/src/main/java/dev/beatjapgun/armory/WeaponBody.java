package dev.beatjapgun.armory;

import java.util.Locale;
import net.minecraft.network.chat.Component;

public enum WeaponBody {
    C96("china", 1928, 8, 6, 21, 4, 20, 144, 2),
    BAYI_CARBINE("china", 1940, 6, 12, 35, 7, 26, 192, 3),
    TYPE_38("japan", 1905, 5, 16, 45, 9, 30, 216, 1),
    TYPE_100("japan", 1942, 16, 3, 23, 3, 32, 224, 4),
    BERGMANN_MP18("china", 1928, 18, 3, 22, 3, 32, 208, 3),
    CZECH_ZB26("china", 1926, 24, 4, 40, 5, 52, 256, 3),
    HANYANG_88("china", 1895, 5, 17, 41, 8, 32, 192, 1),
    LIAO13_RIFLE("china", 1924, 5, 16, 43, 9, 31, 208, 2),
    NAMBU_TYPE14("japan", 1925, 8, 7, 18, 4, 22, 136, 2),
    THOMPSON_M1928("china", 1928, 20, 2, 24, 3, 36, 224, 3),
    TYPE_11_LMG("japan", 1922, 30, 5, 38, 5, 64, 240, 2),
    TYPE_96_LMG("japan", 1936, 30, 4, 42, 6, 55, 272, 2),
    TYPE_99_RIFLE("japan", 1939, 5, 16, 48, 10, 32, 232, 2),
    ZHONGZHENG_RIFLE("china", 1935, 5, 15, 46, 9, 30, 224, 2);

    public final String faction;
    public final int year, capacity, interval, range, damage, reloadTicks, durability;
    public final int slotCount;

    WeaponBody(String faction, int year, int capacity, int interval, int range, int damage,
               int reloadTicks, int durability, int slotCount) {
        this.faction = faction;
        this.year = year;
        this.capacity = capacity;
        this.interval = interval;
        this.range = range;
        this.damage = damage;
        this.reloadTicks = reloadTicks;
        this.durability = durability;
        this.slotCount = slotCount;
    }

    public String id() { return name().toLowerCase(Locale.ROOT); }
    public Component title() { return Component.translatable("item.beatjapgun." + id()); }
}
