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
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

public final class WorkshopScreen extends AbstractContainerScreen<WorkshopMenu> {
    private static final int WIDTH = 304, HEIGHT = 235;
    private static final Identifier PANEL = Armory.id("textures/gui/container/workshop.png");
    private static final int TEXT = 0xff383e38, ALERT = 0xff962e1a, TITLE = 0xfffff5d5;
    private static final int FRAME = 0xff41677b;
    private record Status(String lamp, int color, Component text, Component hint, int alertSlot) {
        static Status ready(Component hint) {
            return new Status("lamp_run", 0xffc3f6ae, Component.translatable("gui.beatjapgun.machine.ready"), hint, -1);
        }

        static Status idle(String key, Component hint) {
            return new Status("lamp_idle", 0xffe3e6d9, label(key), hint, -1);
        }

        static Status missing(int slot, Component hint) {
            return warning(slot, Component.translatable("gui.beatjapgun.panel.lack"), hint);
        }

        static Status warning(int slot, Component text, Component hint) {
            return new Status("lamp_wait", 0xffffda85, text, hint, slot);
        }
    }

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
    private static Component label(String key, Object... args) { return Component.translatable("armory.beatjapgun." + key, args); }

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
            makeKit[i] = action("make_kit", WorkshopMenu.makeKitButton(i), 247, 34 + i * 36, 48);
        refreshAction();
    }

    private Button action(String key, int id, int x, int y, int width) {
        return action(label(key), () -> id, x, y, width);
    }

    private Button action(Component name, IntSupplier id, int x, int y, int width) {
        return addRenderableWidget(new ActionButton(name, id, x, y, width));
    }

    private final class ActionButton extends Button {
        ActionButton(Component name, IntSupplier id, int x, int y, int width) {
            super(leftPos + x, topPos + y, width, 19, name,
                    b -> minecraft.gameMode.handleInventoryButtonClick(menu.containerId, id.getAsInt()), DEFAULT_NARRATION);
        }

        @Override protected void extractContents(GuiGraphicsExtractor g, int mx, int my, float partial) {
            boolean focus = isHoveredOrFocused();
            String sprite = !active ? "action_disabled" : focus ? "action_highlighted" : "action";
            icon(g, sprite, getX(), getY(), getWidth(), getHeight());
            // Inactive widget messages carry a gray style that overrides the panel color.
            var line = fit(active ? getMessage() : getMessage().plainCopy(), getWidth() - 4);
            g.text(font, line, getX() + (getWidth() - font.width(line)) / 2, getY() + 5,
                    !active ? 0xffefeee1 : focus ? 0xff342516 : TITLE, false);
        }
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
        hint(switchPage, null);
        assemble.visible = stripGun.visible = !showKits;
        plans = showKits ? WorkshopEmplacement.RECIPES.stream().map(menu::kitPlan).toList() : List.of();
        for (int i = 0; i < kits.size(); i++) {
            var button = makeKit[i];
            button.visible = showKits;
            button.active = showKits && free && plans.get(i).ready();
            if (showKits) hint(button, kitStatus(i).hint());
        }
        previousBlank.visible = nextBlank.visible = makeBlank.visible = parts;
        previousBlank.active = nextBlank.active = parts && free;
        makeBlank.active = parts && free && menu.canMakeBlank();
        if (parts) {
            hint(previousBlank, label("previous_blank"));
            hint(nextBlank, label("next_blank"));
            hint(makeBlank, makeBlank.active ? null : slotHint(missingPart()));
        }
        hint(assemble, assemble.active ? null : label("need_workpiece"));
        hint(stripGun, label(stripGun.active ? "strip_hint" : "need_plated_gun"));
        hint(stripFitting, label(stripFitting.active ? "strip_hint" : "need_plated_fitting"));
        hint(plate, platingHint());
    }

    private void hint(Button button, @Nullable Component reason) {
        if (!menu.getCarried().isEmpty()) reason = label("clear_cursor");
        if (font.width(button.getMessage()) > button.getWidth() - 4) {
            var full = button.getMessage().copy();
            if (reason != null) full.append("\n").append(reason);
            reason = full;
        }
        button.setTooltip(reason == null ? null : Tooltip.create(reason));
    }

    private int missingPart() {
        if (!menu.getSlot(WorkshopMenu.BARREL).hasItem()) return WorkshopMenu.BARREL;
        if (menu.blankNeedsStock() && !menu.getSlot(WorkshopMenu.STOCK).hasItem()) return WorkshopMenu.STOCK;
        return WorkshopMenu.RECEIVER;
    }

    private Component platingHint() {
        if (menu.platingFitting().isEmpty()) return label("plating_fitting_hint");
        if (!menu.getSlot(WorkshopMenu.PLATING_MATERIAL).hasItem()) return label("plating_material_hint");
        return label("plating_path");
    }

    private Status kitStatus(int i) {
        var plan = plans.get(i);
        if (plan.output() < 0) return new Status("lamp_stop", 0xffffb396, label("kit_full"), label("kit_full"), -1);
        if (plan.ready()) return Status.ready(label("kit_info"));
        var missing = kits.get(i).getHoverName().copy();
        var materials = WorkshopEmplacement.RECIPES.get(i).materials();
        for (int j = 0; j < materials.size(); j++) {
            if (plan.missing()[j] > 0)
                missing.append("\n").append(label(materials.get(j).label())).append(" ").append(label("kit_missing", plan.missing()[j]));
        }
        return Status.missing(-1, missing);
    }

    private Status status(int preview, int mx, int my) {
        if (!menu.getCarried().isEmpty()) return Status.idle("holding", label("clear_cursor"));
        boolean material = menu.getSlot(WorkshopMenu.PLATING_MATERIAL).hasItem();
        boolean fitting = !menu.platingFitting().isEmpty();
        boolean empty = menu.showingBlanks() && !menu.getSlot(WorkshopMenu.BARREL).hasItem()
                && !menu.getSlot(WorkshopMenu.RECEIVER).hasItem() && !menu.getSlot(WorkshopMenu.STOCK).hasItem();
        if ((material || fitting) && (empty || isHovering(233, 153, 64, 64, mx, my))) {
            if (plate.active) return Status.ready(label("plate"));
            if (!material && stripFitting.active) return Status.ready(label("strip_fitting"));
            if (material && fitting)
                return Status.warning(WorkshopMenu.PLATING_MATERIAL, label("wrong_material"), platingHint());
            return Status.missing(fitting ? WorkshopMenu.PLATING_MATERIAL : WorkshopMenu.PLATING_FITTING, platingHint());
        }
        if (!plans.isEmpty()) return kitStatus(preview);
        if (menu.body() != null) return Status.ready(assemble.getMessage());
        if (empty) return Status.idle("waiting", label("workshop_hint"));
        if (makeBlank.active) return Status.ready(makeBlank.getMessage());
        int missing = missingPart();
        if (menu.getSlot(missing).hasItem()) return Status.warning(missing, label("wrong_receiver"), slotHint(missing));
        return Status.missing(missing, slotHint(missing));
    }

    @Override protected void containerTick() {
        super.containerTick();
        refreshAction();
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        // The future 18x22 tab starts outside the wide panel at (304,30).
        g.blit(RenderPipelines.GUI_TEXTURED, PANEL, leftPos, topPos, 0, 0, WIDTH, HEIGHT, WIDTH, HEIGHT);
    }

    private static void icon(GuiGraphicsExtractor g, String name, int x, int y, int w, int h) {
        g.blitSprite(RenderPipelines.GUI_TEXTURED, Armory.id("container/workshop/" + name), x, y, w, h);
    }

    private FormattedCharSequence fit(Component text, int width) {
        return font.width(text) > width ? ComponentRenderUtils.clipText(text, font, width) : text.getVisualOrderText();
    }

    private void tooltip(GuiGraphicsExtractor g, Component text, int mx, int my) {
        g.setTooltipForNextFrame(font, font.split(text, Math.min(220, width / 2 - 18)), mx, my);
    }

    private void centered(GuiGraphicsExtractor g, Component text, int cx, int y, int span, int color, int mx, int my) {
        var line = fit(text, span);
        g.text(font, line, cx - font.width(line) / 2, y, color, false);
        if (font.width(text) > span && isHovering(cx - span / 2, y, span, font.lineHeight, mx, my))
            tooltip(g, text, mx, my);
    }

    private void header(GuiGraphicsExtractor g, Status state, int mx, int my) {
        var name = fit(title, 92);
        g.text(font, name, 37, 9, TITLE, false);
        if (font.width(title) > 92 && isHovering(37, 9, 92, font.lineHeight, mx, my)) tooltip(g, title, mx, my);
        int start = 37 + font.width(name) + 6;
        var body = menu.body();
        if (body != null) {
            var faction = Component.translatable("faction.beatjapgun." + body.faction);
            int end = 204 - font.width(faction);
            g.text(font, faction, end, 9, TITLE, false);
            g.fill(end - 5, 9, end - 4, 17, 0xff97b5a0);
            centered(g, body.title(), (start + end - 9) / 2, 9, end - 9 - start, TITLE, mx, my);
        } else {
            centered(g, label(plans.isEmpty() ? "blank_plan" : "show_kits"), (start + 204) / 2, 9, 204 - start, TITLE, mx, my);
        }
        icon(g, state.lamp(), 211, 8, 9, 9);
        var line = fit(state.text(), 70);
        g.text(font, line, 257 - font.width(line) / 2, 9, state.color(), false);
        if (isHovering(208, 5, 86, 15, mx, my)) {
            var hint = font.width(state.text()) > 70 ? state.text().copy().append("\n").append(state.hint()) : state.hint();
            tooltip(g, hint, mx, my);
        }
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        int preview = 0;
        for (int i = 0; i < plans.size(); i++)
            if (isHovering(72, 27 + i * 34, 223, 34, mx, my)) preview = i;
        var state = status(preview, mx, my);
        header(g, state, mx, my);
        centered(g, label(menu.workpiece().getItem() instanceof HistoricGun ? "gun_input" : "workpiece"),
                39, 30, 56, TEXT, mx, my);
        if (menu.workpiece().isEmpty()) icon(g, "plus", 31, 42, 16, 16);
        ItemStack item;
        String caption;
        if (!plans.isEmpty()) {
            extractKits(g, preview, mx, my);
            item = kits.get(preview);
            caption = "kit_preview";
        } else if (menu.body() == null) {
            extractParts(g, state.alertSlot(), mx, my);
            item = Armory.blank(menu.blankBody()).getDefaultInstance();
            caption = "blank_preview";
        } else {
            extractDrawing(g, menu.body(), mx, my);
            item = menu.previewGun();
            caption = "gun_preview";
        }

        g.text(font, fit(playerInventoryTitle, 56), inventoryLabelX, inventoryLabelY, TEXT, false);
        if (font.width(playerInventoryTitle) > 56 && isHovering(inventoryLabelX, inventoryLabelY, 56, font.lineHeight, mx, my))
            tooltip(g, playerInventoryTitle, mx, my);
        centered(g, label(caption), 37, 141, 60, TEXT, mx, my);
        g.pose().pushMatrix();
        g.pose().translate(13, 168);
        g.pose().scale(3);
        g.item(item, 0, 0);
        g.pose().popMatrix();

        if (menu.platingFitting().isEmpty()) icon(g, "fitting", 239, 155, 16, 16);
        else centered(g, tierLabel(menu.platingFitting()), 265, 220, 66, TEXT, mx, my);
        if (!menu.getSlot(WorkshopMenu.PLATING_MATERIAL).hasItem()) icon(g, "ingot", 275, 155, 16, 16);
        if (state.alertSlot() >= 0) {
            var slot = menu.getSlot(state.alertSlot());
            icon(g, "alert_slot", slot.x - 2, slot.y - 2, 20, 20);
        }
        if (!menu.getCarried().isEmpty()) {
            for (int i = 0; i < WorkshopMenu.INVENTORY_START; i++) {
                var slot = menu.getSlot(i);
                if (slot.mayPlace(menu.getCarried())) icon(g, "match", slot.x - 2, slot.y - 2, 20, 20);
            }
        }
    }

    private void extractDrawing(GuiGraphicsExtractor g, WeaponBody body, int mx, int my) {
        icon(g, "drawing", 72, 28, 224, 100);
        centered(g, label("fittings"), 39, 68, 56, TEXT, mx, my);
        for (int i = 0; i < body.slotCount; i++) {
            var slot = menu.getSlot(WorkshopMenu.slotFor(i));
            icon(g, "socket", slot.x - 1, slot.y - 1, 18, 18);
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

    private void extractKits(GuiGraphicsExtractor g, int preview, int mx, int my) {
        centered(g, label("kit_inputs"), 39, 74, 56, TEXT, mx, my);
        boolean full = plans.get(preview).output() < 0;
        centered(g, label("kit_output"), 39, 87, 56, full ? ALERT : TEXT, mx, my);
        centered(g, label(full ? "kit_full" : "kit_info"), 212, 141, 168, full ? ALERT : TEXT, mx, my);
        for (int i = 0; i < kits.size(); i++) {
            int y = 27 + 34 * i;
            if (i > 0) g.fill(74, y - 1, 294, y, 0xffa3a89e);
            if (i == preview) g.fill(72, y, 245, y + 33, 0xffe3e6d9);
            icon(g, "result", 73, y + 2, 28, 29);
            if (plans.get(i).output() < 0) icon(g, "alert_output", 73, y + 2, 28, 28);
            g.fakeItem(kits.get(i), 79, y + 8);
            centered(g, kits.get(i).getHoverName(), 173, y + 1, 141, TEXT, mx, my);
            var materials = WorkshopEmplacement.RECIPES.get(i).materials();
            for (int j = 0; j < materials.size(); j++) {
                var material = materials.get(j);
                int cx = 103 + (2 * j + 1) * 141 / (2 * materials.size());
                int missing = plans.get(i).missing()[j];
                var cost = label(material.label()).copy().append("×" + material.count());
                var status = missing == 0 ? label("kit_ready") : label("kit_missing", missing);
                centered(g, cost, cx, y + 12, 141 / materials.size() - 1, TEXT, mx, my);
                centered(g, status, cx, y + 23, 141 / materials.size() - 1, missing == 0 ? 0xff30574c : ALERT, mx, my);
            }
        }
    }

    private void extractParts(GuiGraphicsExtractor g, int alert, int mx, int my) {
        centered(g, menu.blankBody().title(), 183, 34, 124, TEXT, mx, my);
        for (int i = WorkshopMenu.BARREL; i <= WorkshopMenu.STOCK; i++) {
            var slot = menu.getSlot(i);
            String key = i == WorkshopMenu.BARREL ? "parts_barrel" : i == WorkshopMenu.RECEIVER ? "parts_receiver" : "parts_stock";
            boolean optional = i == WorkshopMenu.STOCK && !menu.blankNeedsStock();
            centered(g, label(key), slot.x + 8, 52, 52, alert == i ? ALERT : optional ? 0xff686f66 : TEXT, mx, my);
            icon(g, "slot", slot.x - 1, slot.y - 1, 18, 18);
        }
        centered(g, slotHint(WorkshopMenu.RECEIVER), 183, 92, 216, alert == WorkshopMenu.RECEIVER ? ALERT : TEXT, mx, my);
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

    private Component slotHint(int index) {
        return switch (index) {
            case WorkshopMenu.PLATING_FITTING -> label("plating_fitting_hint");
            case WorkshopMenu.PLATING_MATERIAL -> label("plating_material_hint");
            case WorkshopMenu.BARREL -> label("need_barrel");
            case WorkshopMenu.RECEIVER -> label(menu.blankNeedsBlueprint() ? "parts_blueprint_receiver" : "parts_plain_receiver");
            case WorkshopMenu.STOCK -> label(menu.blankNeedsStock() ? "need_stock" : "parts_no_stock");
            default -> label("fitting_hint");
        };
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (hoveredSlot == null || hoveredSlot.hasItem() || !menu.getCarried().isEmpty()) return;
        if (hoveredSlot.index == 0)
            g.setTooltipForNextFrame(font, List.of(label("place_blank"), label("refit_hint")), Optional.empty(), mx, my);
        else if (hoveredSlot.index < WorkshopMenu.INVENTORY_START) tooltip(g, slotHint(hoveredSlot.index), mx, my);
    }

    private static Component tierLabel(ItemStack stack) {
        var tier = Component.translatable("material_tier.beatjapgun." + MaterialTier.of(stack).getSerializedName());
        return label("material_tier", tier);
    }

    @Override protected List<Component> getTooltipFromContainerItem(ItemStack stack) {
        var lines = super.getTooltipFromContainerItem(stack);
        if (!stack.is(Armory.FITTINGS)) return lines;
        var tooltip = new ArrayList<>(lines);
        tooltip.add(1, tierLabel(stack).copy().withStyle(ChatFormatting.GRAY));
        return tooltip;
    }
}
