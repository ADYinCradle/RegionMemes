package dev.beatjapgun.armory;

import java.util.Locale;
import net.minecraft.network.chat.Component;

public enum WeaponBody {
    C96("china", 1928, 8, 6, 21, 4, 20, 144, 2),
    BAYI_CARBINE("china", 1940, 6, 12, 35, 7, 26, 192, 3),
    TYPE_38("japan", 1905, 5, 16, 45, 9, 30, 216, 1),
    TYPE_100("japan", 1942, 16, 3, 23, 3, 32, 224, 4);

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
