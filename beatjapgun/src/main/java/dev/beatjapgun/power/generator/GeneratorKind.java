package dev.beatjapgun.power.generator;

import dev.beatjapgun.armory.Armory;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

public enum GeneratorKind {
    STEAM("steam_generator", 40, 80),
    CHARCOAL("charcoal_gas_generator", 45, 70),
    DIESEL("diesel_generator", 120, 60),
    WATER_WHEEL("water_wheel_generator", 30, 0),
    WIND("wind_turbine", 35, 0);

    private static final ResourceKey<Item> DIESEL_BUCKET = ResourceKey.create(Registries.ITEM, Armory.id("diesel_bucket"));
    final String id;
    public final int output, burnTicks;

    GeneratorKind(String id, int output, int seconds) {
        this.id = id;
        this.output = output;
        burnTicks = seconds * 20;
    }

    public boolean ambient() { return burnTicks == 0; }
    int slots() { return ambient() ? 0 : this == DIESEL ? 2 : 1; }

    boolean accepts(ItemStack stack) {
        return switch (this) {
            case STEAM -> stack.is(ItemTags.COALS);
            case CHARCOAL -> stack.is(Items.CHARCOAL);
            case DIESEL -> stack.is(DIESEL_BUCKET);
            case WATER_WHEEL, WIND -> false;
        };
    }
}
