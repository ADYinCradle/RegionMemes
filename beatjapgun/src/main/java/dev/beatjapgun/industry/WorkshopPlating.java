package dev.beatjapgun.industry;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

public final class WorkshopPlating {
    private static final TagKey<Item> GOLD = material("ingots/gold"), DIAMOND = material("gems/diamond");
    private static final TagKey<Item> NETHERITE = material("ingots/netherite"), STAR = material("nether_stars");

    private WorkshopPlating() {}

    private static TagKey<Item> material(String path) {
        return TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", path));
    }

    public static boolean isMaterial(ItemStack stack) {
        return stack.is(GOLD) || stack.is(DIAMOND) || stack.is(NETHERITE) || stack.is(STAR);
    }

    public static @Nullable MaterialTier nextTier(MaterialTier current, ItemStack material) {
        return switch (current) {
            case FACTORY -> material.is(GOLD) ? MaterialTier.GOLD : material.is(DIAMOND) ? MaterialTier.DIAMOND : null;
            case DIAMOND -> material.is(NETHERITE) ? MaterialTier.NETHERITE : null;
            case NETHERITE -> material.is(STAR) ? MaterialTier.STAR : null;
            case GOLD, STAR, COMPRESSED_GOLD -> null;
        };
    }
}
