package dev.beatjapgun.industry.client;

import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.ComponentRenderUtils;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import org.jspecify.annotations.Nullable;

public abstract class MachineScreen<M extends AbstractContainerMenu> extends AbstractContainerScreen<M> {
    protected static final int INK = 0xff404040, WARNING = 0xff842e26;

    protected MachineScreen(M menu, Inventory inventory, Component title) {
        super(menu, inventory, title, 176, 166);
        titleLabelY = 5;
        inventoryLabelY = 73;
    }

    protected static Component machine(String key, Object... args) {
        return Component.translatable("gui.beatjapgun.machine." + key, args);
    }

    protected void labels(GuiGraphicsExtractor g, int mx, int my, Component status, boolean damaged) {
        int x = 168 - font.width(status);
        int available = x - titleLabelX - 5;
        if (font.width(title) > available) {
            g.text(font, ComponentRenderUtils.clipText(title, font, available), titleLabelX, titleLabelY, INK, false);
            if (isHovering(titleLabelX, titleLabelY, available, font.lineHeight, mx, my))
                g.setTooltipForNextFrame(font, font.split(title, Math.min(220, width / 2 - 18)), mx, my);
        } else g.text(font, title, titleLabelX, titleLabelY, INK, false);
        g.text(font, status, x, titleLabelY, damaged ? WARNING : INK, false);
        g.text(font, playerInventoryTitle, inventoryLabelX, inventoryLabelY, INK, false);
    }

    protected void readout(GuiGraphicsExtractor g, Component text, int y) {
        g.text(font, text, 108 - font.width(text) / 2, y, INK, false);
    }

    protected void gauge(GuiGraphicsExtractor g, Identifier sprite, int x, int y, int w, int h, int value, int total) {
        if (value == 0) return;
        int filled = Math.ceilDiv(h * value, total);
        g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite, w, h, 0, h - filled,
                leftPos + x, topPos + y + h - filled, w, filled);
    }

    protected @Nullable Component slotHint(int index) { return null; }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (hoveredSlot != null && !hoveredSlot.hasItem() && menu.getCarried().isEmpty()) {
            var hint = slotHint(hoveredSlot.index);
            if (hint != null) g.setComponentTooltipForNextFrame(font, List.of(hint), mx, my);
        }
    }
}
