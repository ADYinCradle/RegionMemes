package dev.beatjapgun.industry.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.SteelFurnaceMenu;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class SteelFurnaceScreen extends AbstractContainerScreen<SteelFurnaceMenu> {
    private static final int WIDTH = 176, HEIGHT = 166;
    private static final Identifier BACKGROUND = Armory.id("textures/gui/container/steel_furnace.png");
    private static final Identifier HEAT = Armory.id("container/steel_furnace/lit_progress");
    private static final Identifier PROGRESS = Armory.id("container/steel_furnace/burn_progress");

    public SteelFurnaceScreen(SteelFurnaceMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, WIDTH, HEIGHT);
        titleLabelY = 4;
        inventoryLabelY = 71;
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(SteelFurnaceBlock.MENU.get(), SteelFurnaceScreen::new);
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
