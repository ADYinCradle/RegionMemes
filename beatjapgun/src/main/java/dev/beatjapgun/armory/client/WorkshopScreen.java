package dev.beatjapgun.armory.client;

import dev.beatjapgun.armory.*;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

public final class WorkshopScreen extends AbstractContainerScreen<WorkshopMenu> {
    private static final int WIDTH = 304, HEIGHT = 235;
    private static final Identifier CHEST = Identifier.withDefaultNamespace("textures/gui/container/generic_54.png");
    private static final int PAPER = 0xff091a29, GRID = 0xff172d40, GRID_MAJOR = 0xff284153;
    private static final int FRAME = 0xff41677b, WELL = 0xff0b2032, INK = 0xffe8f4f1, MUTED = 0xffb2d2dc;
    private static final int MINT = 0xff83cb93, GOLD = 0xffe8d69e, VANILLA_TEXT = 0xff404040;
    private Button assemble;

    public WorkshopScreen(WorkshopMenu menu, Inventory inv, Component title) {
        super(menu, inv, title, WIDTH, HEIGHT);
        inventoryLabelX = 72;
        inventoryLabelY = 141;
    }
    private static Component label(String key) { return Component.translatable("armory.beatjapgun." + key); }

    @Override protected void init() {
        super.init();
        assemble = addRenderableWidget(Button.builder(label("assemble"), b -> {
            if (minecraft.gameMode != null) minecraft.gameMode.handleInventoryButtonClick(menu.containerId, WorkshopMenu.ASSEMBLE);
        }).bounds(leftPos + 216, topPos + 134, 80, 19).build());
        refreshAction();
    }

    private void refreshAction() {
        assemble.active = menu.body() != null && menu.getCarried().isEmpty();
        assemble.setMessage(label(menu.workpiece().getItem() instanceof HistoricGun ? "retrieve" : "assemble"));
    }

    @Override protected void containerTick() {
        super.containerTick();
        refreshAction();
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        g.pose().pushMatrix();
        g.pose().translate(leftPos, topPos);
        // Grow the chest's blank panel while preserving its pixel corners, edges and inventory at 1:1.
        chestBand(g, 0, 6, 0, 6);
        chestBand(g, 6, HEIGHT-12, 6, 8);
        chestBand(g, HEIGHT-6, 6, 216, 6);
        g.blit(RenderPipelines.GUI_TEXTURED, CHEST, 71, 154, 7, 139, 162, 76, 256, 256);

        g.fill(7, 19, 297, 132, 0xff373737);
        g.fill(8, 20, 297, 132, 0xffffffff);
        g.fill(8, 20, 296, 131, PAPER);
        for (int x = 12; x < 296; x += 8)
            g.fill(x, 20, x+1, 131, (x-12)%32 == 0 ? GRID_MAJOR : GRID);
        for (int y = 25; y < 131; y += 8)
            g.fill(8, y, 296, y+1, (y-25)%32 == 0 ? GRID_MAJOR : GRID);
        g.fill(69, 23, 70, 128, FRAME);
        g.pose().popMatrix();
    }

    private static void chestBand(GuiGraphicsExtractor g, int y, int height, int v, int srcHeight) {
        g.blit(RenderPipelines.GUI_TEXTURED, CHEST, 0, y, 0, v, 6, height, 6, srcHeight, 256, 256);
        g.blit(RenderPipelines.GUI_TEXTURED, CHEST, 6, y, 6, v, WIDTH-12, height, 164, srcHeight, 256, 256);
        g.blit(RenderPipelines.GUI_TEXTURED, CHEST, WIDTH-6, y, 170, v, 6, height, 6, srcHeight, 256, 256);
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        super.extractLabels(g, mx, my);
        var body = menu.body();
        if (body != null) {
            var faction = Component.translatable("faction.beatjapgun." + body.faction);
            int split = WIDTH - 16 - font.width(faction);
            g.text(font, body.title(), split - 8 - font.width(body.title()), 6, VANILLA_TEXT, false);
            g.fill(split - 4, 7, split - 3, 15, 0xff888888);
            g.text(font, faction, split + 2, 6, VANILLA_TEXT, false);
        }
        centered(g, label(menu.workpiece().getItem() instanceof HistoricGun ? "gun_input" : "workpiece"), 39, 27, MUTED);
        socketFrame(g, menu.getSlot(0), true);
        if (menu.workpiece().isEmpty()) {
            g.fill(38, 46, 40, 54, FRAME);
            g.fill(35, 49, 43, 51, FRAME);
        }
        if (body == null) {
            centered(g, label("place_blank"), 176, 65, INK);
            centered(g, label("refit_hint"), 176, 82, MUTED);
        } else {
            centered(g, label("fittings"), 39, 68, MUTED);
            for (int i = 0; i < body.slotCount; i++) {
                var slot = menu.getSlot(WorkshopMenu.slotFor(i));
                socketFrame(g, slot, false);
                if (slot == hoveredSlot && slot.hasItem()) {
                    var p = WorkshopDrawing.anchor(body, menu.fitting(i), 192, 58);
                    int x = slot.x+18, y = slot.y+8, endX = 81+p.x(), endY = 47+p.y();
                    int elbow = 74 + 2*i;
                    dashedAxis(g, x, y, elbow, y, FRAME);
                    dashedAxis(g, elbow, y, elbow, endY, FRAME);
                    dashedAxis(g, elbow, endY, endX, endY, FRAME);
                }
            }
            WorkshopDrawing.draw(g, body, menu.fittings(), 81, 47, 192, 58);
        }
    }

    @Override protected void renderSlotContents(GuiGraphicsExtractor g, ItemStack stack, Slot slot, @Nullable String count) {
        if (slot.index > 0 && slot.index < WorkshopMenu.INVENTORY_START) {
            var part = Armory.moduleOf(stack);
            if (part != null) {
                WorkshopDrawing.drawSlot(g, part, slot.x, slot.y);
                g.itemDecorations(font, stack, slot.x, slot.y, count);
                return;
            }
        }
        super.renderSlotContents(g, stack, slot, count);
    }

    private void centered(GuiGraphicsExtractor g, Component text, int x, int y, int color) {
        boardLabel(g, text, x - font.width(text)/2, y, color);
    }

    private void boardLabel(GuiGraphicsExtractor g, Component text, int x, int y, int color) {
        g.fill(x-2, y-1, x+font.width(text)+2, y+font.lineHeight+1, PAPER);
        g.text(font, text, x, y, color, false);
    }

    private void socketFrame(GuiGraphicsExtractor g, Slot slot, boolean input) {
        int x = slot.x-2, y = slot.y-2;
        boolean matches = !menu.getCarried().isEmpty() && slot.mayPlace(menu.getCarried());
        int color = matches ? MINT : (input || slot.hasItem() ? GOLD : 0xff99caff);
        g.fill(x, y, x+20, y+20, WELL);
        g.outline(x, y, 20, 20, matches ? MINT : FRAME);
        g.fill(x, y, x+5, y+1, color);
        g.fill(x, y, x+1, y+5, color);
        g.fill(x+15, y+19, x+20, y+20, color);
        g.fill(x+19, y+15, x+20, y+20, color);
    }

    private static void dashedAxis(GuiGraphicsExtractor g, int x0, int y0, int x1, int y1, int color) {
        boolean vertical = x0 == x1;
        int low = vertical ? Math.min(y0,y1) : Math.min(x0,x1);
        int high = vertical ? Math.max(y0,y1) : Math.max(x0,x1);
        for (int p = low; p < high; p += 5) {
            int end = Math.min(p+3, high);
            if (vertical) g.fill(x0, p, x0+1, end, color);
            else g.fill(p, y0, end, y0+1, color);
        }
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (hoveredSlot == null || hoveredSlot.hasItem() || !menu.getCarried().isEmpty()) return;
        if (hoveredSlot.index == 0) g.setTooltipForNextFrame(font, label("place_blank"), mx, my);
        if (hoveredSlot.index > 0 && hoveredSlot.index < WorkshopMenu.INVENTORY_START && hoveredSlot.isActive())
            g.setTooltipForNextFrame(font, label("fitting_hint"), mx, my);
    }
}
