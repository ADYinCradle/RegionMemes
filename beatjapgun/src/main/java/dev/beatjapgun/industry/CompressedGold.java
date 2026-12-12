package dev.beatjapgun.industry;

import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.Items;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.AnvilUpdateEvent;

public final class CompressedGold {
    private CompressedGold() {}

    public static void register() { NeoForge.EVENT_BUS.addListener(CompressedGold::blockAnvilEnchanting); }

    private static void blockAnvilEnchanting(AnvilUpdateEvent event) {
        if (event.getLeft().is(Items.GOLD_BLOCK) && event.getRight().has(DataComponents.STORED_ENCHANTMENTS)) {
            event.setCanceled(true);
        }
    }
}
