package dev.beatjapgun.power.processor.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.processor.ProcessorBlock;
import dev.beatjapgun.power.processor.ProcessorBlockEntity;
import dev.beatjapgun.power.processor.ProcessorKind;
import dev.beatjapgun.power.processor.ProcessorMenu;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class ProcessorScreen extends AbstractContainerScreen<ProcessorMenu> {
    private static final Identifier WATER_SLOT = Armory.id("container/oil_refinery/water_bucket_slot");
    private static final Identifier OIL = Armory.id("container/oil_refinery/oil_fill");
    private final Identifier background, arrow, energy;

    private ProcessorScreen(ProcessorMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, 176, 166);
        titleLabelY = 4;
        inventoryLabelY = 71;
        var path = "container/" + menu.kind.id;
        background = Armory.id("textures/gui/" + path + ".png");
        arrow = Armory.id(path + "/burn_progress");
        energy = Armory.id(path + "/energy_fill");
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(ProcessorBlock.MENU.get(), ProcessorScreen::new);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        g.blit(RenderPipelines.GUI_TEXTURED, background, leftPos, topPos, 0, 0, 176, 166, 256, 256);
        int width = Math.ceilDiv(24 * menu.progress(), menu.kind.ticks);
        if (width > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, arrow, 24, 16, 0, 0,
                leftPos + 80, topPos + 35, width, 16);
        gauge(g, energy, 153, menu.energy(), menu.kind.capacity);
        if (menu.kind == ProcessorKind.OIL_REFINERY) {
            gauge(g, OIL, 139, menu.oil(), ProcessorBlockEntity.BUCKET_MB);
            var water = menu.getSlot(ProcessorKind.WATER);
            if (!water.hasItem()) g.blitSprite(RenderPipelines.GUI_TEXTURED, WATER_SLOT, leftPos + water.x, topPos + water.y, 16, 16);
        }
    }

    private void gauge(GuiGraphicsExtractor g, Identifier sprite, int x, int amount, int total) {
        if (amount == 0) return;
        int height = Math.ceilDiv(40 * amount, total);
        g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite, 8, 40, 0, 40 - height,
                leftPos + x, topPos + 23 + 40 - height, 8, height);
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        super.extractLabels(g, mx, my);
        if (menu.damaged()) {
            var text = Component.translatable("gui.beatjapgun.machine.damaged");
            g.text(font, text, 168 - font.width(text), titleLabelY, 0xff823e35, false);
        }
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(153, 23, 8, 40, mx, my)) {
            g.setTooltipForNextFrame(font, Component.literal(menu.energy() + " / " + menu.kind.capacity + " FE"), mx, my);
        } else if (isHovering(80, 35, 24, 16, mx, my)) {
            g.setTooltipForNextFrame(font, Component.literal(menu.progress() * 100 / menu.kind.ticks + "%  "
                    + menu.kind.fePerTick + " FE/t"), mx, my);
        } else if (menu.kind == ProcessorKind.OIL_REFINERY && isHovering(139, 23, 8, 40, mx, my)) {
            g.setTooltipForNextFrame(font, Component.translatable("container.beatjapgun.processor.oil",
                    menu.oil(), ProcessorBlockEntity.BUCKET_MB), mx, my);
        }
    }
}
