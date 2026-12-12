package dev.beatjapgun.industry.client;

import dev.beatjapgun.armory.Armory;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.ComponentRenderUtils;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;

public abstract class PanelScreen<M extends AbstractContainerMenu> extends MachineScreen<M> {
    protected static final int TEXT = 0xff383e38, ALERT = 0xff962e1a;
    private final Identifier background;
    private final String sprites;

    protected enum Lamp {
        RUN("lamp_run", 0xffc3f6ae), IDLE("lamp_idle", 0xffe3e6d9),
        WAIT("lamp_wait", 0xffffda85), STOP("lamp_stop", 0xffffb396);

        final String sprite;
        final int color;

        Lamp(String sprite, int color) {
            this.sprite = sprite;
            this.color = color;
        }
    }

    protected PanelScreen(M menu, Inventory inventory, Component title, String id) {
        super(menu, inventory, title, 202);
        background = Armory.id("textures/gui/container/" + id + ".png");
        sprites = "container/" + id + "/";
        titleLabelX = 37;
        titleLabelY = 9;
        inventoryLabelY = 108;
    }

    protected static Component panel(String key, Object... args) {
        return Component.translatable("gui.beatjapgun.panel." + key, args);
    }

    protected Identifier sprite(String name) { return Armory.id(sprites + name); }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        // Keep the right edge from (176,30) clear for the side settings tab.
        g.blit(RenderPipelines.GUI_TEXTURED, background, leftPos, topPos, 0, 0, imageWidth, imageHeight, imageWidth, imageHeight);
    }

    protected void icon(GuiGraphicsExtractor g, String name, int x, int y, int w, int h) {
        g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite(name), leftPos + x, topPos + y, w, h);
    }

    protected void needle(GuiGraphicsExtractor g, int x, int value, int total) {
        icon(g, "needle_" + Math.round(10f * value / total), x, 44, 46, 28);
    }

    protected void centered(GuiGraphicsExtractor g, Component text, int cx, int y, int color) {
        g.text(font, text, cx - font.width(text) / 2, y, color, false);
    }

    protected FormattedCharSequence fit(Component label, int width) {
        return font.width(label) > width ? ComponentRenderUtils.clipText(label, font, width) : label.getVisualOrderText();
    }

    protected void header(GuiGraphicsExtractor g, int mx, int my, Lamp lamp, Component status) {
        g.text(font, fit(title, 65), titleLabelX, titleLabelY, 0xfffff5d5, false);
        g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite(lamp.sprite), 107, 8, 9, 9);
        var line = fit(status, 46);
        g.text(font, line, 141 - font.width(line) / 2, 9, lamp.color, false);
        g.text(font, playerInventoryTitle, inventoryLabelX, inventoryLabelY, TEXT, false);
        if (isHovering(104, 5, 62, 15, mx, my)) g.setTooltipForNextFrame(font, status, mx, my);
        else if (font.width(title) > 65 && isHovering(37, 9, 65, font.lineHeight, mx, my))
            g.setTooltipForNextFrame(font, title, mx, my);
    }
}
