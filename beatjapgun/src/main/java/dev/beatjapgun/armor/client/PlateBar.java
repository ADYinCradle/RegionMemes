package dev.beatjapgun.armor.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.industry.GunTierConfig;
import java.util.List;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterItemDecorationsEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class PlateBar {
    @SubscribeEvent
    public static void register(RegisterItemDecorationsEvent event) {
        for (var item : List.of(Items.LEATHER_CHESTPLATE, Items.CHAINMAIL_CHESTPLATE, Items.GOLDEN_CHESTPLATE,
                Items.IRON_CHESTPLATE, Items.DIAMOND_CHESTPLATE, Items.NETHERITE_CHESTPLATE))
            event.register(item, PlateBar::render);
    }

    private static boolean render(GuiGraphicsExtractor graphics, Font font, ItemStack stack, int x, int y) {
        var plates = ArmorPlates.of(stack);
        if (plates.isEmpty()) return false;
        double remaining = 0, capacity = 0;
        for (var plate : plates) {
            remaining += plate.remaining();
            capacity += GunTierConfig.capacity(plate.tier());
        }
        int width = Math.clamp(Math.round(13 * remaining / capacity), 1, 13);
        graphics.fill(RenderPipelines.GUI, x + 2, y + 15, x + 2 + width, y + 16, 0xFF985E3A);
        return false;
    }
}
