package dev.beatjapgun.industry.client;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.io.MachineIO;
import dev.beatjapgun.power.io.client.MachineIoWindow;
import dev.beatjapgun.power.io.menu.MachineIOMenu;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.ComponentRenderUtils;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.Slot;
import org.jspecify.annotations.Nullable;

import static com.mojang.blaze3d.platform.InputConstants.MOUSE_BUTTON_LEFT;

public abstract class PanelScreen<M extends AbstractContainerMenu> extends MachineScreen<M> {
    protected static final int TEXT = 0xff383e38, ALERT = 0xff962e1a;
    private final Identifier background;
    private final String sprites;
    private @Nullable MachineIoWindow io;
    private int capturedButton = -1;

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

    @Override protected void init() {
        super.init();
        if (menu instanceof MachineIOMenu && menu.slots.size() > 36)
            leftPos = Math.min(leftPos, Math.max(0, width - imageWidth - 18));
    }

    protected final boolean ioOpen() { return io != null; }
    protected void ioChanged() {}

    private void setWindow(@Nullable MachineIoWindow window) {
        io = window;
        clearFocus();
        hoveredSlot = null;
        isQuickCrafting = false;
        quickCraftSlots.clear();
        ioChanged();
    }

    @Override public void extractContents(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractContents(g, mx, my, partial);
        if (!(menu instanceof MachineIOMenu machine)) return;
        var settings = machine.faceSettings();
        if (settings == null) return;
        if (!(minecraft.level.getBlockEntity(settings.pos()) instanceof MachineIO)) {
            if (ioOpen()) setWindow(null);
            return;
        }
        g.nextStratum();
        MachineIoWindow.tab(g, leftPos, topPos, mx, my, ioOpen());
        if (io != null) io.extract(g, leftPos, topPos, mx, my, settings);
    }

    @Override protected void extractSlot(GuiGraphicsExtractor g, Slot slot, int mx, int my) {
        if (!ioOpen() || slot.y >= 104) super.extractSlot(g, slot, mx, my);
    }

    @Override protected boolean isHovering(int x, int y, int w, int h, double mx, double my) {
        return !(ioOpen() && y >= 26 && y < 104) && super.isHovering(x, y, w, h, mx, my);
    }

    private boolean onTab(double x, double y) {
        return MachineIoWindow.onTab(x - leftPos, y - topPos)
                && menu instanceof MachineIOMenu machine && machine.faceSettings() != null;
    }

    private boolean covered(double x, double y) {
        return ioOpen() && x >= leftPos + 4 && x < leftPos + 172 && y >= topPos + 26 && y < topPos + 104;
    }

    @Override public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
        double x = event.x(), y = event.y();
        if (onTab(x, y)) {
            capturedButton = event.button();
            if (event.button() == MOUSE_BUTTON_LEFT) {
                var machine = (MachineIOMenu) menu;
                var pos = machine.faceSettings().pos();
                if (ioOpen()) setWindow(null);
                else if (minecraft.level.getBlockEntity(pos) instanceof MachineIO)
                    setWindow(new MachineIoWindow(machine, minecraft.level.getBlockState(pos)));
            }
            return true;
        }
        if (covered(x, y)) {
            capturedButton = event.button();
            io.press(x - leftPos, y - topPos, event);
            return true;
        }
        return super.mouseClicked(event, doubleClick);
    }

    @Override public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
        if (capturedButton == event.button()) {
            if (io != null) io.drag(event.x() - leftPos, event.y() - topPos, dx, dy);
            return true;
        }
        return covered(event.x(), event.y()) || onTab(event.x(), event.y()) || super.mouseDragged(event, dx, dy);
    }

    @Override public boolean mouseReleased(MouseButtonEvent event) {
        if (capturedButton == event.button()) {
            capturedButton = -1;
            if (io != null) io.release(event.x() - leftPos, event.y() - topPos);
            return true;
        }
        if (covered(event.x(), event.y()) || onTab(event.x(), event.y())) {
            isQuickCrafting = false;
            quickCraftSlots.clear();
            return true;
        }
        return super.mouseReleased(event);
    }

    @Override public boolean mouseScrolled(double x, double y, double sx, double sy) {
        return covered(x, y) || onTab(x, y) || super.mouseScrolled(x, y, sx, sy);
    }

    @Override public boolean keyPressed(KeyEvent event) {
        if (ioOpen() && event.isEscape()) {
            setWindow(null);
            return true;
        }
        return super.keyPressed(event);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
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
