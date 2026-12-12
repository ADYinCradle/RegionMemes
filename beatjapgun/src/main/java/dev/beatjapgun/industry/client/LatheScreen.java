package dev.beatjapgun.industry.client;

import com.mojang.blaze3d.platform.InputConstants;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.LatheBlockEntity;
import dev.beatjapgun.industry.LatheMenu;
import dev.beatjapgun.industry.MachineLathe;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.Identifier;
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

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class LatheScreen extends AbstractContainerScreen<LatheMenu> {
    private static final int WIDTH = 176, HEIGHT = 166;
    private static final int LIST_X = 44, LIST_Y = 17, COLUMNS = 4, ROWS = 3, CELL_WIDTH = 16, CELL_HEIGHT = 18;
    private static final int SCROLL_X = 111, SCROLL_WIDTH = 12, THUMB_HEIGHT = 15, SCROLL_TRAVEL = 39;
    private static final int PROGRESS_X = 140, PROGRESS_Y = 25, PROGRESS_WIDTH = 24, PROGRESS_HEIGHT = 3;
    private static final Identifier BACKGROUND = Armory.id("textures/gui/container/machine_lathe.png");
    private static final Identifier SLOT = Identifier.withDefaultNamespace("container/slot");
    private static final Identifier RECIPE = sprite("recipe"), SELECTED = sprite("recipe_selected"),
            HOVERED = sprite("recipe_highlighted"), SCROLLER = sprite("scroller"), DISABLED = sprite("scroller_disabled"),
            BLUEPRINT_GHOST = sprite("blueprint_slot");

    private final List<ItemStack> previews;
    private int firstRow;
    private boolean draggingScroll;

    public LatheScreen(LatheMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, WIDTH, HEIGHT);
        previews = menu.recipes().stream().map(entry -> entry.recipe().result().create()).toList();
        titleLabelY = 4;
        inventoryLabelY = 71;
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
        g.blit(RenderPipelines.GUI_TEXTURED, BACKGROUND, leftPos, topPos, 0, 0, WIDTH, HEIGHT, WIDTH, HEIGHT);
        var blueprint = menu.getSlot(LatheBlockEntity.BLUEPRINT);
        if (!blueprint.hasItem())
            g.blitSprite(RenderPipelines.GUI_TEXTURED, BLUEPRINT_GHOST, leftPos + blueprint.x, topPos + blueprint.y, 16, 16);
        // The panel has no wells for the two copy ingredients.
        for (int i = LatheBlockEntity.TEMPLATE; i <= LatheBlockEntity.COPY_BASE; i++) {
            var slot = menu.getSlot(i);
            g.blitSprite(RenderPipelines.GUI_TEXTURED, SLOT, leftPos + slot.x - 1, topPos + slot.y - 1, 18, 18);
        }
        int start = firstRow * COLUMNS;
        int end = Math.min(menu.recipes().size(), start + COLUMNS * ROWS);
        int hovered = recipeAt(mx, my);
        for (int i = start; i < end; i++) {
            int x = leftPos + LIST_X + (i - start) % COLUMNS * CELL_WIDTH;
            int y = topPos + LIST_Y + (i - start) / COLUMNS * CELL_HEIGHT;
            var result = previews.get(i);
            var background = i == menu.selectedRecipeIndex() ? SELECTED : i == hovered ? HOVERED : RECIPE;
            g.blitSprite(RenderPipelines.GUI_TEXTURED, background, x, y, CELL_WIDTH, CELL_HEIGHT);
            g.fakeItem(result, x, y + 1);
            g.itemDecorations(font, result, x, y + 1);
        }
        int scroll = maxFirstRow();
        int thumbY = scroll == 0 ? 0 : firstRow * SCROLL_TRAVEL / scroll;
        g.blitSprite(RenderPipelines.GUI_TEXTURED, scroll == 0 ? DISABLED : SCROLLER,
                leftPos + SCROLL_X, topPos + LIST_Y + thumbY, SCROLL_WIDTH, THUMB_HEIGHT);
    }

    private Component status() {
        if (menu.damaged()) return Component.translatable("gui.beatjapgun.machine.damaged");
        if (menu.paused()) return label("paused");
        return menu.energy() >= LatheBlockEntity.FE_PER_TICK ? label("electric", menu.energy()) : label("fuel");
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        super.extractLabels(g, mx, my);
        var status = status();
        int x = WIDTH - 8 - font.width(status);
        if (x >= titleLabelX + font.width(title) + 4)
            g.text(font, status, x, titleLabelY, menu.damaged() ? 0xff842e26 : 0xff404040, false);
        int filled = menu.progress() * PROGRESS_WIDTH / LatheBlockEntity.WORK_TICKS;
        boolean stopped = menu.paused() || menu.damaged();
        g.fill(PROGRESS_X, PROGRESS_Y, PROGRESS_X + PROGRESS_WIDTH, PROGRESS_Y + PROGRESS_HEIGHT,
                stopped ? 0xff80613e : 0xff717171);
        if (filled > 0) g.fill(PROGRESS_X, PROGRESS_Y, PROGRESS_X + filled, PROGRESS_Y + PROGRESS_HEIGHT,
                stopped ? 0xffcca369 : 0xff507e53);
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (!menu.getCarried().isEmpty()) return;
        if (hoveredSlot != null && !hoveredSlot.hasItem()) {
            var name = switch (hoveredSlot.index) {
                case LatheBlockEntity.BLUEPRINT -> "blueprint";
                case LatheBlockEntity.TEMPLATE -> "template";
                case LatheBlockEntity.COPY_BASE -> "copy_base";
                default -> null;
            };
            if (name != null) {
                g.setTooltipForNextFrame(font, label(name), mx, my);
                return;
            }
        }
        if (mx >= leftPos + PROGRESS_X && mx < leftPos + PROGRESS_X + PROGRESS_WIDTH
                && my >= topPos + PROGRESS_Y && my < topPos + PROGRESS_Y + PROGRESS_HEIGHT) {
            g.setTooltipForNextFrame(font, status(), mx, my);
            return;
        }
        int index = recipeAt(mx, my);
        if (index < 0) return;
        var recipe = menu.recipes().get(index).recipe();
        var lines = new ArrayList<>(getTooltipFromContainerItem(previews.get(index)));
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
        Component name;
        if (ingredient.display() instanceof SlotDisplay.TagSlotDisplay tag && tag.tag().unwrapKey().isPresent()) {
            var id = tag.tag().unwrapKey().get().location();
            name = Component.translatableWithFallback(id.toLanguageKey("tag.item"), "#" + id);
        } else {
            name = ingredient.items().findFirst().map(holder -> holder.value().getDefaultInstance().getHoverName())
                    .orElseGet(() -> label("ingredient"));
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

    private int maxFirstRow() { return Math.max(0, Math.ceilDiv(menu.recipes().size(), COLUMNS) - ROWS); }

    private void scrollTo(double y) {
        double fraction = (y - topPos - LIST_Y - THUMB_HEIGHT / 2.0) / SCROLL_TRAVEL;
        firstRow = (int) Math.round(Mth.clamp(fraction, 0, 1) * maxFirstRow());
    }

    private boolean inRecipeList(double x, double y) {
        return x >= leftPos + LIST_X && x < leftPos + SCROLL_X + SCROLL_WIDTH
                && y >= topPos + LIST_Y && y < topPos + LIST_Y + ROWS * CELL_HEIGHT;
    }

    private boolean inScrollBar(double x, double y) { return inRecipeList(x, y) && x >= leftPos + SCROLL_X; }

    private int recipeAt(double x, double y) {
        if (!inRecipeList(x, y) || x >= leftPos + LIST_X + COLUMNS * CELL_WIDTH) return -1;
        int column = (int) (x - leftPos - LIST_X) / CELL_WIDTH;
        int row = (int) (y - topPos - LIST_Y) / CELL_HEIGHT + firstRow;
        int recipe = row * COLUMNS + column;
        return recipe < menu.recipes().size() ? recipe : -1;
    }

    private static MutableComponent label(String key, Object... args) { return Component.translatable("gui.beatjapgun.lathe." + key, args); }
    private static Component gunName(String id) { return Component.translatable("item.beatjapgun." + id); }
    private static Identifier sprite(String name) { return Armory.id("container/machine_lathe/" + name); }
}
