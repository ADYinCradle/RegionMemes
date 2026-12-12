package dev.beatjapgun.armor;

import com.mojang.serialization.Codec;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public enum PlateTier {
    IRON("iron_plate_insert", "ingots/iron", 16, .76),
    STEEL("carburized_steel_plate", "ingots/steel", 24, .79),
    DIAMOND("diamond_laminate_plate", "gems/diamond", 32, .82),
    NETHERITE("netherite_lined_plate", "ingots/netherite", 40, .84);

    static final Codec<PlateTier> CODEC = Codec.intRange(1, 4).xmap(i -> values()[i - 1], tier -> tier.ordinal() + 1);
    public final String id;
    public final TagKey<Item> material;
    public final double defaultCapacity, defaultShotShare;
    private DeferredItem<PlateItem> plate;
    private DeferredItem<Item> broken;

    PlateTier(String id, String material, double capacity, double shotShare) {
        this.id = id;
        this.material = TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", material));
        this.defaultCapacity = capacity;
        this.defaultShotShare = shotShare;
    }

    public Item plate() { return plate.get(); }
    public Item broken() { return broken.get(); }

    public static List<DeferredItem<? extends Item>> register(DeferredRegister.Items items) {
        var plates = new ArrayList<DeferredItem<? extends Item>>();
        for (var tier : values()) {
            tier.plate = items.registerItem(tier.id, p -> new PlateItem(tier.properties(p), tier));
            tier.broken = items.registerSimpleItem(tier.id + "_broken", tier::properties);
            plates.add(tier.plate);
            plates.add(tier.broken);
        }
        return plates;
    }

    private Item.Properties properties(Item.Properties properties) {
        return this == NETHERITE ? properties.fireResistant() : properties;
    }
}
