package dev.beatjapgun.armory.client;

import dev.beatjapgun.armory.*;
import dev.beatjapgun.armory.WorkshopModule.Socket;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;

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
        g.fill(55, 23, 56, 128, FRAME);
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
        centered(g, label(menu.workpiece().getItem() instanceof HistoricGun ? "gun_input" : "workpiece"), 31, 48, MUTED);
        socketFrame(g, menu.getSlot(0), true);
        if (menu.workpiece().isEmpty()) {
            g.fill(27, 75, 29, 83, FRAME);
            g.fill(24, 78, 32, 80, FRAME);
        }
        if (body == null) {
            centered(g, label("place_blank"), 176, 65, INK);
            centered(g, label("refit_hint"), 176, 82, MUTED);
        } else {
            for (var socket : body.sockets) drawLeader(g, body, socket);
            WorkshopDrawing.draw(g, body, menu.fitting(Socket.OPTIC) == WorkshopModule.SCOPE,
                    menu.fitting(Socket.MAGAZINE) == WorkshopModule.EXTENDED_MAGAZINE,
                    81, 47, 192, 58);
            for (var socket : body.sockets) {
                var slot = menu.getSlot(WorkshopMenu.slotFor(socket));
                socketFrame(g, slot, false);
                int labelX = slot.x < 150 ? slot.x + 22 : slot.x - 6 - font.width(socket.title());
                boardLabel(g, socket.title(), labelX, slot.y+4, slot.hasItem() ? GOLD : MUTED);
                if (!slot.hasItem()) ghost(g, slot, socket);
            }
        }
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

    private void drawLeader(GuiGraphicsExtractor g, WeaponBody body, Socket kind) {
        var s = menu.getSlot(WorkshopMenu.slotFor(kind));
        boolean top = s.y < 70, fitted = s.hasItem();
        int x = s.x+8, y = top ? s.y+18 : s.y-2;
        int endX = switch (kind) {
            case CHARM -> 103;
            case MAGAZINE -> body == WeaponBody.C96 ? 164 : (fitted ? 174 : 180);
            case OPTIC -> body == WeaponBody.TYPE_100 ? 169 : 159;
            case AMMUNITION -> body == WeaponBody.C96 ? 218 : (body == WeaponBody.BAYI_CARBINE ? 223 : 247);
        };
        int endY = switch (kind) {
            case CHARM -> 74;
            case MAGAZINE -> fitted ? 89 : 82;
            case OPTIC -> fitted ? 57 : 65;
            case AMMUNITION -> body == WeaponBody.C96 ? 62 : 71;
        };
        int elbowY = switch (kind) {
            case CHARM -> 58;
            case OPTIC -> 52;
            case MAGAZINE -> 99;
            case AMMUNITION -> 94;
        };
        int color = fitted ? 0xff89a8ad : 0xff557889;
        dashedAxis(g, x, y, x, elbowY, color);
        dashedAxis(g, x, elbowY, endX, elbowY, color);
        dashedAxis(g, endX, elbowY, endX, endY, color);
        g.fill(endX, endY, endX+1, endY+1, color);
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

    private static void ghost(GuiGraphicsExtractor g, Slot slot, Socket kind) {
        int x = slot.x+8, y = slot.y+8, color = 0xff7197bd;
        switch (kind) {
            case OPTIC -> {
                g.outline(x-3, y-3, 6, 6, color);
                g.fill(x-5, y, x+5, y+1, color);
                g.fill(x, y-5, x+1, y+5, color);
            }
            case MAGAZINE -> {
                g.outline(x-3, y-4, 6, 8, color);
                g.fill(x-2, y-1, x+2, y, color);
                g.fill(x-2, y+1, x+2, y+2, color);
            }
            case AMMUNITION, CHARM -> {
                for (int i=-3; i<=3; i++) {
                    int d = 3 - Math.abs(i);
                    g.fill(x-d, y+i, x-d+1, y+i+1, color);
                    g.fill(x+d, y+i, x+d+1, y+i+1, color);
                }
                if (kind == Socket.CHARM) g.fill(x-1, y-1, x+2, y+2, color);
            }
        }
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (hoveredSlot == null || hoveredSlot.hasItem() || !menu.getCarried().isEmpty()) return;
        if (hoveredSlot.index == 0) g.setTooltipForNextFrame(font, label("place_blank"), mx, my);
        var body = menu.body();
        if (body != null) for (var kind : body.sockets) {
            if (hoveredSlot.index != WorkshopMenu.slotFor(kind)) continue;
            var options = Component.empty();
            for (var part : WorkshopModule.values()) if (part.socket == kind) {
                if (!options.getSiblings().isEmpty()) options.append(" / ");
                options.append(part.title());
            }
            g.setTooltipForNextFrame(font, options, mx, my);
        }
    }
}
