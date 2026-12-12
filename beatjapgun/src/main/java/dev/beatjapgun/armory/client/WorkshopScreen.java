package dev.beatjapgun.armory.client;

import dev.beatjapgun.armory.*;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.function.IntSupplier;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.ComponentRenderUtils;
import net.minecraft.client.gui.components.Tooltip;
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
    private Button assemble, plate, stripGun, stripFitting;
    private Button previousBlank, nextBlank, makeBlank, switchPage;
    private final List<ItemStack> kits = WorkshopEmplacement.RECIPES.stream().map(r -> r.result().getDefaultInstance()).toList();
    private final Button[] makeKit = new Button[kits.size()];
    private List<WorkshopMenu.KitPlan> plans = List.of();

    public WorkshopScreen(WorkshopMenu menu, Inventory inv, Component title) {
        super(menu, inv, title, WIDTH, HEIGHT);
        inventoryLabelX = 72;
        inventoryLabelY = 141;
    }
    private static Component label(String key) { return Component.translatable("armory.beatjapgun." + key); }

    @Override protected void init() {
        super.init();
        assemble = action("assemble", WorkshopMenu.ASSEMBLE, 216, 134, 80);
        stripGun = action("strip_gun", WorkshopMenu.STRIP_GUN, 130, 134, 80);
        plate = action("plate", WorkshopMenu.PLATE, 233, 177, 64);
        stripFitting = action("strip_fitting", WorkshopMenu.STRIP_FITTING, 233, 198, 64);
        previousBlank = action("previous", WorkshopMenu.PREVIOUS_BLANK, 77, 28, 38);
        nextBlank = action("next", WorkshopMenu.NEXT_BLANK, 251, 28, 38);
        makeBlank = action(label("make_blank"), () -> WorkshopMenu.makeBlankButton(menu.blankBody()), 135, 108, 96);
        switchPage = action(label("show_kits"), () -> menu.showingKits() ? WorkshopMenu.SHOW_BLANKS : WorkshopMenu.SHOW_KITS,
                12, 105, 54);
        for (int i = 0; i < kits.size(); i++)
            makeKit[i] = action("make_kit", WorkshopMenu.makeKitButton(i), 247, 34 + i * 36, 44);
        refreshAction();
    }

    private Button action(String key, int id, int x, int y, int width) {
        return action(label(key), () -> id, x, y, width);
    }

    private Button action(Component name, IntSupplier id, int x, int y, int width) {
        return addRenderableWidget(Button.builder(name, b -> {
            if (minecraft.gameMode != null) minecraft.gameMode.handleInventoryButtonClick(menu.containerId, id.getAsInt());
        }).bounds(leftPos + x, topPos + y, width, 19).build());
    }

    private void refreshAction() {
        boolean free = menu.getCarried().isEmpty();
        assemble.active = free && menu.body() != null;
        assemble.setMessage(label(menu.workpiece().getItem() instanceof HistoricGun ? "retrieve" : "assemble"));
        plate.active = free && menu.canPlate();
        stripGun.active = free && menu.canStripGun();
        stripFitting.active = free && menu.canStripFitting();
        boolean parts = menu.showingBlanks(), showKits = menu.showingKits();
        switchPage.visible = parts || showKits;
        switchPage.active = free;
        switchPage.setMessage(label(showKits ? "show_blanks" : "show_kits"));
        hint(switchPage, free ? null : "clear_cursor");
        assemble.visible = stripGun.visible = !showKits;
        plans = showKits ? WorkshopEmplacement.RECIPES.stream().map(menu::kitPlan).toList() : List.of();
        for (int i = 0; i < kits.size(); i++) {
            var button = makeKit[i];
            button.visible = showKits;
            button.active = showKits && free && plans.get(i).ready();
            if (showKits) hint(button, !free ? "clear_cursor" : plans.get(i).output() < 0 ? "kit_full" : null);
        }
        previousBlank.visible = nextBlank.visible = makeBlank.visible = parts;
        previousBlank.active = nextBlank.active = parts && free;
        makeBlank.active = parts && free && menu.canMakeBlank();
        if (!free) {
            var clear = Tooltip.create(label("clear_cursor"));
            for (var button : List.of(assemble, plate, stripGun, stripFitting, previousBlank, nextBlank, makeBlank))
                button.setTooltip(clear);
            return;
        }
        if (parts) {
            hint(previousBlank, "previous_blank");
            hint(nextBlank, "next_blank");
            hint(makeBlank, makeBlank.active ? null : missingPart());
        }
        hint(assemble, assemble.active ? null : "need_workpiece");
        hint(stripGun, stripGun.active ? "strip_hint" : "need_plated_gun");
        hint(stripFitting, stripFitting.active ? "strip_hint" : "need_plated_fitting");
        hint(plate, menu.platingFitting().isEmpty() ? "plating_fitting_hint" : "plating_path");
    }

    private static void hint(Button button, @Nullable String key) {
        button.setTooltip(key == null ? null : Tooltip.create(label(key)));
    }

    private String missingPart() {
        if (!menu.getSlot(WorkshopMenu.BARREL).hasItem()) return "need_barrel";
        if (menu.blankNeedsStock() && !menu.getSlot(WorkshopMenu.STOCK).hasItem()) return "need_stock";
        return menu.blankNeedsBlueprint() ? "parts_blueprint_receiver" : "parts_plain_receiver";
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
            int start = titleLabelX + font.width(title) + 6;
            var name = body.title();
            int available = split - 8 - start;
            if (font.width(name) > available) {
                g.text(font, ComponentRenderUtils.clipText(name, font, available), start, 6, VANILLA_TEXT, false);
                if (isHovering(start, 6, available, font.lineHeight, mx, my))
                    g.setTooltipForNextFrame(font, font.split(name, width / 2 - 18), mx, my);
            } else g.text(font, name, split - 8 - font.width(name), 6, VANILLA_TEXT, false);
            g.fill(split - 4, 7, split - 3, 15, 0xff888888);
            g.text(font, faction, split + 2, 6, VANILLA_TEXT, false);
        }
        centered(g, label(menu.workpiece().getItem() instanceof HistoricGun ? "gun_input" : "workpiece"), 39, 27, MUTED);
        socketFrame(g, menu.getSlot(0), true);
        if (menu.workpiece().isEmpty()) {
            g.fill(38, 46, 40, 54, FRAME);
            g.fill(35, 49, 43, 51, FRAME);
        }
        int kitPreview = 0;
        if (!plans.isEmpty()) {
            kitPreview = extractKits(g, mx, my);
        } else if (body == null) {
            extractParts(g, mx, my);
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
        var preview = label(plans.isEmpty() ? "gun_preview" : "kit_preview");
        g.text(font, preview, 37 - font.width(preview) / 2, 141, VANILLA_TEXT, false);
        g.fill(8, 154, 66, 216, WELL);
        g.outline(8, 154, 58, 62, FRAME);
        if (body != null || !plans.isEmpty()) {
            g.pose().pushMatrix();
            g.pose().translate(13, 161);
            g.pose().scale(3);
            g.item(plans.isEmpty() ? menu.previewGun() : kits.get(kitPreview), 0, 0);
            g.pose().popMatrix();
        }
        socketFrame(g, menu.getSlot(WorkshopMenu.PLATING_FITTING), true);
        socketFrame(g, menu.getSlot(WorkshopMenu.PLATING_MATERIAL), true);
    }

    private int extractKits(GuiGraphicsExtractor g, int mx, int my) {
        centered(g, label("kit_inputs"), 39, 74, MUTED);
        centered(g, label("kit_output"), 39, 87, GOLD);
        boolean full = plans.stream().allMatch(p -> p.output() < 0);
        var info = label(full ? "kit_full" : "kit_info");
        g.text(font, info, 296 - font.width(info), 141, full ? 0xff932b21 : VANILLA_TEXT, false);
        int preview = 0;
        for (int i = 0; i < kits.size(); i++) {
            int y = 22 + 36 * i;
            boolean hover = isHovering(72, y, 222, 35, mx, my);
            if (hover) preview = i;
            g.fill(72, y, 245, y + 35, hover ? GRID : PAPER);
            if (i > 0) g.fill(74, y - 1, 292, y, FRAME);
            g.outline(75, y + 8, 20, 20, hover ? GOLD : FRAME);
            g.fakeItem(kits.get(i), 77, y + 10);
            g.text(font, kits.get(i).getHoverName(), 98, y + 2, INK, false);
            var materials = WorkshopEmplacement.RECIPES.get(i).materials();
            for (int j = 0; j < materials.size(); j++) {
                var material = materials.get(j);
                int x = 98 + 45 * j;
                int missing = plans.get(i).missing()[j];
                var cost = label(material.label()).copy().append("×" + material.count());
                var status = missing == 0 ? label("kit_ready") : Component.translatable("armory.beatjapgun.kit_missing", missing);
                g.text(font, cost, x, y + 14, MUTED, false);
                g.text(font, status, x, y + 25, missing == 0 ? MINT : 0xffffa08c, false);
            }
        }
        return preview;
    }

    private void extractParts(GuiGraphicsExtractor g, int mx, int my) {
        var name = menu.blankBody().title();
        if (font.width(name) > 124) {
            g.fill(119, 33, 247, 34 + font.lineHeight + 1, PAPER);
            g.text(font, ComponentRenderUtils.clipText(name, font, 124), 121, 34, INK, false);
            if (isHovering(121, 34, 124, font.lineHeight, mx, my))
                g.setTooltipForNextFrame(font, font.split(name, width / 2 - 18), mx, my);
        } else centered(g, name, 183, 34, INK);
        var barrel = menu.getSlot(WorkshopMenu.BARREL);
        var receiver = menu.getSlot(WorkshopMenu.RECEIVER);
        var stock = menu.getSlot(WorkshopMenu.STOCK);
        centered(g, label("parts_barrel"), barrel.x + 8, 52, MUTED);
        centered(g, label("parts_receiver"), receiver.x + 8, 52, MUTED);
        centered(g, label("parts_stock"), stock.x + 8, 52, menu.blankNeedsStock() ? MUTED : FRAME);
        socketFrame(g, barrel, true);
        socketFrame(g, receiver, true);
        socketFrame(g, stock, menu.blankNeedsStock());
        centered(g, label(menu.blankNeedsBlueprint() ? "parts_blueprint_receiver" : "parts_plain_receiver"), 183, 92, MUTED);
    }

    @Override protected void renderSlotContents(GuiGraphicsExtractor g, ItemStack stack, Slot slot, @Nullable String count) {
        if (slot.index > 0 && slot.index < WorkshopMenu.PLATING_FITTING) {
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
        if (hoveredSlot.index == 0)
            g.setTooltipForNextFrame(font, List.of(label("place_blank"), label("refit_hint")), Optional.empty(), mx, my);
        if (hoveredSlot.index > 0 && hoveredSlot.index < WorkshopMenu.PLATING_FITTING && hoveredSlot.isActive())
            g.setTooltipForNextFrame(font, label("fitting_hint"), mx, my);
        if (hoveredSlot.index == WorkshopMenu.PLATING_FITTING)
            g.setTooltipForNextFrame(font, label("plating_fitting_hint"), mx, my);
        if (hoveredSlot.index == WorkshopMenu.PLATING_MATERIAL)
            g.setTooltipForNextFrame(font, label("plating_material_hint"), mx, my);
        if (hoveredSlot.index == WorkshopMenu.BARREL)
            g.setTooltipForNextFrame(font, label("need_barrel"), mx, my);
        if (hoveredSlot.index == WorkshopMenu.RECEIVER)
            g.setTooltipForNextFrame(font, label(menu.blankNeedsBlueprint() ? "parts_blueprint_receiver" : "parts_plain_receiver"), mx, my);
        if (hoveredSlot.index == WorkshopMenu.STOCK)
            g.setTooltipForNextFrame(font, label(menu.blankNeedsStock() ? "need_stock" : "parts_no_stock"), mx, my);
    }

    @Override protected List<Component> getTooltipFromContainerItem(ItemStack stack) {
        var lines = super.getTooltipFromContainerItem(stack);
        if (!stack.is(Armory.FITTINGS)) return lines;
        var tier = Component.translatable("material_tier.beatjapgun." + MaterialTier.of(stack).getSerializedName());
        var tooltip = new ArrayList<>(lines);
        tooltip.add(1, Component.translatable("armory.beatjapgun.material_tier", tier).withStyle(ChatFormatting.GRAY));
        return tooltip;
    }
}
