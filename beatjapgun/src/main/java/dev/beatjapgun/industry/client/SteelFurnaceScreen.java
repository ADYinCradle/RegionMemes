package dev.beatjapgun.industry.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.SteelFurnaceBlockEntity;
import dev.beatjapgun.industry.SteelFurnaceMenu;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class SteelFurnaceScreen extends MachineScreen<SteelFurnaceMenu> {
    private static final int WIDTH = 176, HEIGHT = 166;
    private static final Identifier BACKGROUND = Armory.id("textures/gui/container/steel_furnace.png");
    private static final Identifier HEAT = Armory.id("container/steel_furnace/lit_progress");
    private static final Identifier PROGRESS = Armory.id("container/steel_furnace/burn_progress");

    public SteelFurnaceScreen(SteelFurnaceMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(SteelFurnaceBlock.MENU.get(), SteelFurnaceScreen::new);
    }

    private Component status() {
        if (menu.damaged()) return machine("damaged");
        if (menu.working()) return machine("progress", (int) (menu.progress() * 100));
        if (!menu.hasRecipe()) return machine("check_inputs");
        return machine(menu.heat() == 0 && !menu.getSlot(SteelFurnaceBlockEntity.FUEL).hasItem()
                ? "no_fuel" : "clear_output");
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        labels(g, mx, my, status(), menu.damaged());
    }

    @Override protected @Nullable Component slotHint(int index) {
        return switch (index) {
            case SteelFurnaceBlockEntity.INPUT_LEFT, SteelFurnaceBlockEntity.INPUT_RIGHT -> machine("smelting_input");
            case SteelFurnaceBlockEntity.FUEL -> machine("fuel");
            case SteelFurnaceBlockEntity.OUTPUT -> machine("output");
            default -> null;
        };
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(55, 36, 14, 14, mx, my))
            g.setTooltipForNextFrame(font, machine("heat", (int) (menu.heat() * 100)), mx, my);
        else if (isHovering(79, 34, 24, 16, mx, my))
            g.setTooltipForNextFrame(font, machine("progress", (int) (menu.progress() * 100)), mx, my);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        g.blit(RenderPipelines.GUI_TEXTURED, BACKGROUND, leftPos, topPos, 0, 0, WIDTH, HEIGHT, WIDTH, HEIGHT);
        int heat = Mth.ceil(menu.heat() * 14);
        if (heat > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, HEAT, 14, 14, 0, 14 - heat,
                leftPos + 55, topPos + 50 - heat, 14, heat);
        int progress = Mth.ceil(menu.progress() * 24);
        if (progress > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, PROGRESS, 24, 16, 0, 0,
                leftPos + 79, topPos + 34, progress, 16);
    }
}
