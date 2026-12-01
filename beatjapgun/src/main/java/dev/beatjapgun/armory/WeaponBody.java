package dev.beatjapgun.armory;

import java.util.Locale;
import net.minecraft.network.chat.Component;

public enum WeaponBody {
    C96(GunType.PISTOL, "china", 1928, 10, 5, 22, 5, 24, 144, 2),
    BAYI_CARBINE(GunType.BOLT_ACTION_RIFLE, "china", 1940, 5, 13, 34, 10, 26, 192, 3),
    TYPE_38(GunType.BOLT_ACTION_RIFLE, "japan", 1905, 5, 15, 55, 10, 30, 216, 1),
    TYPE_100(GunType.SUBMACHINE_GUN, "japan", 1942, 30, 3, 24, 3.5F, 34, 224, 4),
    BERGMANN_MP18(GunType.SUBMACHINE_GUN, "china", 1928, 32, 3, 25, 4, 38, 208, 3),
    CZECH_ZB26(GunType.LIGHT_MACHINE_GUN, "china", 1926, 20, 4, 48, 8, 38, 256, 3),
    HANYANG_88(GunType.BOLT_ACTION_RIFLE, "china", 1895, 5, 18, 40, 10, 34, 288, 1),
    LIAO13_RIFLE(GunType.BOLT_ACTION_RIFLE, "china", 1924, 5, 17, 44, 10, 32, 208, 2),
    NAMBU_TYPE14(GunType.PISTOL, "japan", 1925, 8, 6, 18, 4, 22, 136, 2),
    THOMPSON_M1928(GunType.SUBMACHINE_GUN, "china", 1928, 50, 2, 24, 4, 46, 224, 3),
    TYPE_11_LMG(GunType.LIGHT_MACHINE_GUN, "japan", 1922, 30, 4, 42, 7, 50, 240, 2),
    TYPE_96_LMG(GunType.LIGHT_MACHINE_GUN, "japan", 1936, 30, 4, 46, 7, 42, 272, 2),
    TYPE_99_RIFLE(GunType.BOLT_ACTION_RIFLE, "japan", 1939, 5, 16, 50, 12, 32, 232, 2),
    ZHONGZHENG_RIFLE(GunType.BOLT_ACTION_RIFLE, "china", 1935, 5, 16, 48, 11, 30, 224, 2);

    public enum GunType {
        PISTOL(2.5F, 1.5F, .5F, false, true),
        SUBMACHINE_GUN(3.5F, 1F, .8F, true, true),
        BOLT_ACTION_RIFLE(4F, 4F, .6F, false, false),
        LIGHT_MACHINE_GUN(5F, 2.5F, .8F, true, false);

        public final float spread, recoilPitch, recoilYaw;
        public final boolean automatic, oneHanded;

        GunType(float spread, float recoilPitch, float recoilYaw, boolean automatic, boolean oneHanded) {
            this.spread = spread;
            this.recoilPitch = recoilPitch;
            this.recoilYaw = recoilYaw;
            this.automatic = automatic;
            this.oneHanded = oneHanded;
        }
    }

    public final GunType type;
    public final String faction;
    public final int year, capacity, interval, range, reloadTicks, durability;
    public final float damage;
    public final int slotCount;

    WeaponBody(GunType type, String faction, int year, int capacity, int interval, int range, float damage,
               int reloadTicks, int durability, int slotCount) {
        this.type = type;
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
