package dev.beatjapgun.industry.client;

import com.mojang.blaze3d.platform.InputConstants;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.LatheMenu;
import dev.beatjapgun.industry.MachineLathe;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.display.SlotDisplay;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import net.neoforged.neoforge.common.crafting.SizedIngredient;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import org.jspecify.annotations.Nullable;

import static dev.beatjapgun.industry.LatheBlockEntity.*;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class LatheScreen extends PanelScreen<LatheMenu> {
    private static final int LIST_X = 44, LIST_Y = 43, COLUMNS = 4, CELL = 18;
    private static final int SCROLL_X = 117, SCROLL_WIDTH = 8, THUMB_HEIGHT = 15, SCROLL_TRAVEL = 39;
    private static final int CAPACITY = 2 * WORK_TICKS / ELECTRIC_WORK * FE_PER_TICK;
    private static final String[] GHOSTS = {"ingot_slot", "coal_slot", "output_slot", "blueprint_slot", "template_slot", "base_slot"};

    private final int rows;
    private final List<ItemStack> previews;
    private int firstRow;
    private boolean draggingScroll;

    public LatheScreen(LatheMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, "machine_lathe");
        rows = menu.recipes().size() <= 8 ? 2 : 3;
        previews = menu.recipes().stream().map(entry -> entry.recipe().result().create()).toList();
    }

    @SubscribeEvent public static void menus(RegisterMenuScreensEvent event) {
        event.register(MachineLathe.MENU.get(), LatheScreen::new);
    }

    @SubscribeEvent public static void variantTooltip(ItemTooltipEvent event) {
        var stack = event.getItemStack();
        if (stack.is(Armory.GUN_BLUEPRINT.get()) || stack.is(Armory.GUN_RECEIVER.get())) {
            var gun = stack.get(Armory.BLUEPRINT_GUN.get());
            if (gun != null) event.getToolTip().add(label("gun_variant", gunName(gun)).withStyle(ChatFormatting.GRAY));
        }
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        for (int i = 0; i < GHOSTS.length; i++) {
            var slot = menu.getSlot(i);
            if (!slot.hasItem()) icon(g, GHOSTS[i], slot.x, slot.y, 16, 16);
        }
        if (rows == 2) icon(g, "recipe_caption", 43, 79, 82, 19);
        int start = firstRow * COLUMNS;
        int end = Math.min(previews.size(), start + COLUMNS * rows);
        int hovered = recipeAt(mx, my);
        for (int i = start; i < end; i++) {
            int x = LIST_X + (i - start) % COLUMNS * CELL;
            int y = LIST_Y + (i - start) / COLUMNS * CELL;
            var result = previews.get(i);
            String background = menu.damaged() ? "recipe_disabled" : i == menu.selectedRecipeIndex() ? "recipe_selected"
                    : i == hovered ? "recipe_highlighted" : "recipe";
            icon(g, background, x, y, CELL, CELL);
            g.fakeItem(result, leftPos + x + 1, topPos + y + 1);
            g.itemDecorations(font, result, leftPos + x + 1, topPos + y + 1);
        }
        int scroll = maxFirstRow();
        int thumbY = scroll == 0 ? 0 : firstRow * SCROLL_TRAVEL / scroll;
        icon(g, scroll == 0 ? "scroller_disabled" : "scroller", SCROLL_X, LIST_Y + thumbY, SCROLL_WIDTH, THUMB_HEIGHT);
    }

    private boolean outputBlocked(int index) {
        var slot = menu.getSlot(OUTPUT);
        var output = slot.getItem();
        var result = previews.get(index);
        return !output.isEmpty() && (!ItemStack.isSameItemSameComponents(output, result)
                || output.getCount() + result.getCount() > slot.getMaxStackSize(result));
    }

    private void bar(GuiGraphicsExtractor g, String name, int x, int y, int width, int value, int total) {
        int filled = Math.ceilDiv(width * Math.clamp(value, 0, total), total);
        if (filled > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite(name), width, 5, 0, 0, x, y, filled, 5);
    }

    private void alert(GuiGraphicsExtractor g, int index) {
        var slot = menu.getSlot(index);
        g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_slot"), slot.x - 2, slot.y - 2, 20, 20);
    }

    private int percent() { return menu.progress() * 100 / WORK_TICKS; }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        int index = menu.selectedRecipeIndex();
        boolean electric = menu.energy() >= FE_PER_TICK;
        boolean backup = menu.fueled() || menu.getSlot(FUEL).getItem().has(DataComponents.COOKING_FUEL);
        boolean missing = false, blocked = false, running = false;
        if (menu.damaged()) header(g, mx, my, Lamp.STOP, machine("damaged"));
        else if (menu.paused()) header(g, mx, my, Lamp.IDLE, label("paused"));
        else if (index < 0) header(g, mx, my, Lamp.IDLE, panel("choose"));
        else {
            for (int i = 0; i < GHOSTS.length; i++) {
                if (menu.missingIngredient(i)) {
                    missing = true;
                    alert(g, i);
                }
            }
            if (missing) header(g, mx, my, Lamp.WAIT, panel("lack"));
            else if (outputBlocked(index)) {
                blocked = true;
                var output = menu.getSlot(OUTPUT).getItem();
                header(g, mx, my, Lamp.STOP, panel(output.getCount() == output.getMaxStackSize() ? "blocked" : "unload"));
                g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_output"), 135, 41, 28, 28);
            } else if (!electric && !backup) {
                if (isHovering(104, 5, 62, 15, mx, my)) g.setTooltipForNextFrame(font, label("no_drive"), mx, my);
                header(g, mx, my, Lamp.WAIT, panel("no_drive"));
                alert(g, FUEL);
                g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_gauge"), 51, 108, 33, 9);
            } else {
                running = true;
                header(g, mx, my, Lamp.RUN, panel("cycle", percent()));
            }
        }
        centered(g, panel("feed"), 22, 32, missing ? ALERT : TEXT);
        centered(g, panel("recipes"), 84, 32, TEXT);
        centered(g, panel("product"), 149, 32, blocked ? ALERT : TEXT);
        if (rows == 2) {
            Component caption = index < 0 ? label("select") : Component.translatable("ammo_press.beatjapgun.quantity",
                    previews.get(index).getHoverName(), previews.get(index).getCount());
            var line = fit(caption, 80);
            g.text(font, line, 84 - font.width(line) / 2, 87, TEXT, false);
            if (font.width(caption) > 80 && isHovering(44, 87, 80, 9, mx, my))
                g.setTooltipForNextFrame(font, font.split(caption, Math.min(220, width / 2 - 18)), mx, my);
        }
        bar(g, running ? "progress" : "progress_stopped", 132, 72, 34, menu.progress(), WORK_TICKS);
        bar(g, "energy_fill", 53, 110, 29, menu.energy(), CAPACITY);
        var drive = electric ? panel("motor", ELECTRIC_WORK, menu.energy())
                : backup ? panel("backup", menu.energy()) : panel("need_drive");
        var line = fit(drive, 83);
        g.text(font, line, 168 - font.width(line), inventoryLabelY, electric || backup ? TEXT : ALERT, false);
        if (isHovering(43, 107, 125, 10, mx, my)) g.setComponentTooltipForNextFrame(font,
                List.of(drive, machine("energy", menu.energy(), CAPACITY), machine("consumption", FE_PER_TICK), label("fuel")), mx, my);
    }

    @Override protected @Nullable Component slotHint(int index) {
        return switch (index) {
            case INPUT -> label("input");
            case FUEL -> label("fuel");
            case OUTPUT -> label("output");
            case BLUEPRINT -> label("blueprint");
            case TEMPLATE -> label("template");
            case COPY_BASE -> label("copy_base");
            default -> null;
        };
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (!menu.getCarried().isEmpty()) return;
        if (isHovering(131, 70, 36, 9, mx, my)) {
            g.setComponentTooltipForNextFrame(font, List.of(machine("progress", percent()),
                    machine("consumption", FE_PER_TICK)), mx, my);
            return;
        }
        int index = recipeAt(mx, my);
        if (index < 0) return;
        var recipe = menu.recipes().get(index).recipe();
        var lines = new ArrayList<>(getTooltipFromContainerItem(previews.get(index)));
        if (menu.damaged()) lines.add(machine("damaged"));
        lines.add(requirement(recipe.input()));
        recipe.blueprint().ifPresent(gun -> lines.add(label("needs_blueprint", gunName(gun)).withStyle(ChatFormatting.GRAY)));
        recipe.copyBase().ifPresent(base -> {
            lines.add(requirement(SizedIngredient.of(Armory.ORDNANCE_UPGRADE_TEMPLATE.get(), 1)));
            lines.add(requirement(base));
        });
        g.setTooltipForNextFrame(font, lines, Optional.empty(), mx, my);
    }

    private static Component requirement(SizedIngredient sized) {
        var ingredient = sized.ingredient();
        Component name = ingredient.items().findFirst().map(holder -> holder.value().getDefaultInstance().getHoverName())
                .orElseGet(() -> label("ingredient"));
        if (ingredient.display() instanceof SlotDisplay.TagSlotDisplay tag && tag.tag().unwrapKey().isPresent()) {
            var id = tag.tag().unwrapKey().get().location();
            name = Component.translatableWithFallback(id.toLanguageKey("gui.beatjapgun.lathe.tag"), name.getString());
        }
        return label("needs_material", sized.count(), name).withStyle(ChatFormatting.GRAY);
    }

    @Override public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
        if (event.button() == InputConstants.MOUSE_BUTTON_LEFT) {
            int recipe = recipeAt(event.x(), event.y());
            if (recipe >= 0 && !menu.damaged() && minecraft.gameMode != null) {
                minecraft.gameMode.handleInventoryButtonClick(menu.containerId, recipe);
                minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_STONECUTTER_SELECT_RECIPE, 1F));
                return true;
            }
            if (maxFirstRow() > 0 && inScrollBar(event.x(), event.y())) {
                draggingScroll = true;
                scrollTo(event.y());
                return true;
            }
        }
        return super.mouseClicked(event, doubleClick);
    }

    @Override public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
        if (!draggingScroll) return super.mouseDragged(event, dx, dy);
        scrollTo(event.y());
        return true;
    }

    @Override public boolean mouseReleased(MouseButtonEvent event) {
        if (!draggingScroll) return super.mouseReleased(event);
        draggingScroll = false;
        return true;
    }

    @Override public boolean mouseScrolled(double mx, double my, double sx, double sy) {
        if (sy != 0 && inRecipeList(mx, my) && maxFirstRow() > 0) {
            firstRow = Mth.clamp(firstRow - (int) Math.signum(sy), 0, maxFirstRow());
            return true;
        }
        return super.mouseScrolled(mx, my, sx, sy);
    }

    private int maxFirstRow() { return Math.max(0, Math.ceilDiv(menu.recipes().size(), COLUMNS) - rows); }

    private void scrollTo(double y) {
        double fraction = (y - topPos - LIST_Y - THUMB_HEIGHT / 2.0) / SCROLL_TRAVEL;
        firstRow = (int) Math.round(Mth.clamp(fraction, 0, 1) * maxFirstRow());
    }

    private boolean inRecipeList(double x, double y) {
        return !ioOpen() && x >= leftPos + LIST_X && x < leftPos + SCROLL_X + SCROLL_WIDTH
                && y >= topPos + LIST_Y && y < topPos + LIST_Y + rows * CELL;
    }

    private boolean inScrollBar(double x, double y) { return inRecipeList(x, y) && x >= leftPos + SCROLL_X; }

    private int recipeAt(double x, double y) {
        if (!inRecipeList(x, y) || x >= leftPos + LIST_X + COLUMNS * CELL) return -1;
        int column = (int) (x - leftPos - LIST_X) / CELL;
        int row = (int) (y - topPos - LIST_Y) / CELL + firstRow;
        int recipe = row * COLUMNS + column;
        return recipe < menu.recipes().size() ? recipe : -1;
    }

    private static MutableComponent label(String key, Object... args) { return Component.translatable("gui.beatjapgun.lathe." + key, args); }
    private static Component gunName(String id) { return Component.translatable("item.beatjapgun." + id); }
}
