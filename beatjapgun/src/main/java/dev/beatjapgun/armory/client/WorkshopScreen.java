package dev.beatjapgun.armory.client;

import dev.beatjapgun.armory.*;
import java.util.Arrays;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;

public final class WorkshopScreen extends AbstractContainerScreen<WorkshopMenu> {
    private static final int WIDTH = 292, HEIGHT = 213;
    private static final int INK = 0xffe7e2ca, MUTED = 0xffb1b9a6, BRASS = 0xffe4bf75;
    private final Button[] models = new Button[2], sockets = new Button[4], modules = new Button[5];
    private final Button[] factions = new Button[2], eras = new Button[3];
    private boolean japan;
    private int era;
    private List<WeaponBody> catalog = List.of();
    private ItemStack lastWorkpiece = ItemStack.EMPTY;

    public WorkshopScreen(WorkshopMenu menu, Inventory inv, Component title) { super(menu, inv, title, WIDTH, HEIGHT); }
    private static Component label(String key) { return Component.translatable("armory.beatjapgun." + key); }
    private Button button(int x, int y, int w, int h, Component text, Runnable action) {
        return addRenderableWidget(Button.builder(text, b -> action.run()).bounds(leftPos+x, topPos+y, w, h).build());
    }
    private void send(int id) { if (minecraft.gameMode != null) minecraft.gameMode.handleInventoryButtonClick(menu.containerId, id); }

    @Override protected void init() {
        super.init();
        factions[0] = button(8, 26, 65, 17, Component.translatable("faction.beatjapgun.china"), () -> { japan = false; refresh(); });
        factions[1] = button(75, 26, 65, 17, Component.translatable("faction.beatjapgun.japan"), () -> { japan = true; refresh(); });
        for (int i=0; i<eras.length; i++) {
            final int index = i;
            eras[i] = button(8+45*i, 45, 43, 16, label("era" + i), () -> { era = index; refresh(); });
        }
        for (int i=0; i<models.length; i++) {
            final int index = i;
            models[i] = button(8, 68+25*i, 132, 22, Component.empty(), () -> send(WorkshopMenu.FORGE + catalog.get(index).ordinal()));
        }
        for (int i=0; i<sockets.length; i++) {
            final int index = i;
            sockets[i] = button(152+32*i, 65, 30, 19, Component.empty(), () -> send(WorkshopMenu.SOCKET + index));
        }
        for (var part : WorkshopModule.values()) {
            modules[part.ordinal()] = button(152+26*part.ordinal(), 98, 24, 20, Component.empty(),
                    () -> send(WorkshopMenu.INSTALL+part.ordinal()));
            modules[part.ordinal()].setTooltip(Tooltip.create(part.title().copy().append("\n").append(part.description())));
        }
        refresh();
    }

    private void refresh() {
        catalog = Arrays.stream(WeaponBody.values()).filter(b -> b.faction.equals(japan ? "japan" : "china"))
                .filter(b -> era == 0 || (era == 1 ? b.year < 1940 : b.year >= 1940)).toList();
        factions[0].active = japan;
        factions[1].active = !japan;
        for (int i=0; i<eras.length; i++) eras[i].active = i != era;
        for (int i=0; i<models.length; i++) {
            var row = models[i];
            row.visible = i < catalog.size();
            if (row.visible) {
                var body = catalog.get(i);
                row.setMessage(body.title());
                row.setTooltip(Tooltip.create(body.dateNote().copy().append("\n").append(Component.translatable(
                        "armory.beatjapgun.forge_hint", new ItemStack(Armory.blank(body)).getHoverName()))));
            }
        }
        var stack = menu.gunStack();
        lastWorkpiece = stack.copy();
        HistoricGun gun = stack.getItem() instanceof HistoricGun g ? g : null;
        var load = GunLoadout.of(stack);
        for (int i=0; i<sockets.length; i++) {
            var box = sockets[i];
            box.visible = gun != null && i < gun.body.sockets.size();
            if (box.visible) {
                var slot = gun.body.sockets.get(i);
                var installed = load.installed(slot);
                box.setMessage(installed == null ? slot.title() : Component.empty());
                box.setTooltip(Tooltip.create(installed == null ? slot.title().copy().append("\n").append(label("socket_hint")) :
                        installed.title().copy().append("\n").append(label("remove_hint"))));
            }
        }
        for (var part : WorkshopModule.values()) {
            modules[part.ordinal()].active = gun != null && gun.body.sockets.contains(part.socket) &&
                    load.installed(part.socket) == null;
        }
    }

    @Override protected void containerTick() {
        super.containerTick();
        if (!ItemStack.matches(lastWorkpiece, menu.gunStack())) refresh();
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        int x = leftPos, y = topPos;
        g.fill(x,y,x+WIDTH,y+HEIGHT,0xff272e2d);
        g.outline(x,y,WIDTH,HEIGHT,0xffb8a176);
        g.fill(x+2,y+2,x+WIDTH-2,y+21,0xff384541);
        g.fill(x+5,y+23,x+144,y+120,0xff343c38);
        g.fill(x+147,y+23,x+WIDTH-5,y+120,0xff202825);
        g.fill(x+6,y+121,x+WIDTH-6,y+122,0xff77745e);
        for (var slot : menu.slots) {
            int sx=x+slot.x-1, sy=y+slot.y-1;
            g.fill(sx,sy,sx+18,sy+18,0xff19201e);
            g.outline(sx,sy,18,18,0xff6c796d);
        }
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        g.text(font, title, 9, 7, BRASS, false);
        g.text(font, label("catalog"), 80, 7, MUTED, false);
        g.text(font, label("fittings"), 152, 26, INK, false);
        g.text(font, label("module_shelf"), 152, 87, MUTED, false);
        int selectedFaction = japan ? 75 : 8;
        g.fill(selectedFaction+2, 40, selectedFaction+63, 42, BRASS);
        g.fill(10+45*era, 58, 49+45*era, 60, BRASS);
        var stack = menu.gunStack();
        if (stack.getItem() instanceof HistoricGun gun) {
            var state = GunLoadout.of(stack);
            g.text(font, gun.body.title(), 176, 38, INK, false);
            g.text(font, Component.translatable("armory.beatjapgun.ammo_count", state.rounds(), state.capacity(gun.body)),
                    176, 50, MUTED, false);
            for (int i=0;i<gun.body.sockets.size();i++) {
                var installed = state.installed(gun.body.sockets.get(i));
                if (installed != null) g.item(new ItemStack(Armory.module(installed)),159+32*i,67);
            }
        } else {
            g.text(font, label("insert_body"), 176, 42, MUTED, false);
        }
        for (int i=0; i<catalog.size(); i++) {
            var body = catalog.get(i);
            g.item(new ItemStack(Armory.gun(body)), 11, 71+25*i);
            var year = Integer.toString(body.year);
            g.text(font, year, 136-font.width(year), 75+25*i, BRASS, true);
        }
        for (var part : WorkshopModule.values()) g.item(new ItemStack(Armory.module(part)),156+26*part.ordinal(),100);
        g.text(font, playerInventoryTitle, 8, 123, MUTED, false);
        var hint = menu.feedback().getString();
        g.text(font, font.plainSubstrByWidth(hint, 216), 67, 123, BRASS, false);
    }
}
