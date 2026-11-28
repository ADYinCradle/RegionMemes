package dev.beatjapgun.armory;

import java.util.List;
import java.util.Locale;
import net.minecraft.network.chat.Component;
import static dev.beatjapgun.armory.WorkshopModule.Socket.*;

public enum WeaponBody {
    C96("china", 1928, 8, 6, 21, 4, 20, 144, MAGAZINE, AMMUNITION),
    BAYI_CARBINE("china", 1940, 6, 12, 35, 7, 26, 192, OPTIC, AMMUNITION, CHARM),
    TYPE_38("japan", 1905, 5, 16, 45, 9, 30, 216, OPTIC),
    TYPE_100("japan", 1942, 16, 3, 23, 3, 32, 224, MAGAZINE, AMMUNITION, OPTIC, CHARM);

    public final String faction;
    public final int year, capacity, interval, range, damage, reloadTicks, durability;
    public final List<WorkshopModule.Socket> sockets;

    WeaponBody(String faction, int year, int capacity, int interval, int range, int damage,
               int reloadTicks, int durability, WorkshopModule.Socket... sockets) {
        this.faction = faction;
        this.year = year;
        this.capacity = capacity;
        this.interval = interval;
        this.range = range;
        this.damage = damage;
        this.reloadTicks = reloadTicks;
        this.durability = durability;
        this.sockets = List.of(sockets);
    }

    public String id() { return name().toLowerCase(Locale.ROOT); }
    public Component title() { return Component.translatable("item.beatjapgun." + id()); }
    public Component dateNote() { return Component.translatable("history.beatjapgun." + id()); }
}
