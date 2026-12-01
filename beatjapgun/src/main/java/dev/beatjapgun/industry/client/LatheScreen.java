package dev.beatjapgun.industry.client;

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
    private static final int WIDTH = 216, HEIGHT = 194;
    private static final int LIST_X = 130, LIST_Y = 24, COLUMNS = 4, ROWS = 4, CELL = 18;
    private static final int SCROLL_X = LIST_X + COLUMNS * CELL + 2, THUMB = 15, TRACK = ROWS * CELL;
    private static final int LABEL_COLOR = 0xff404040;
    private static final Identifier BACKGROUND = Armory.id("textures/gui/container/machine_lathe.png");
    private static final Identifier SLOT = Identifier.withDefaultNamespace("container/slot");
    private static final Identifier RECIPE = sprite("recipe"), SELECTED = sprite("recipe_selected"),
            HOVERED = sprite("recipe_highlighted"), SCROLLER = sprite("scroller"), DISABLED = sprite("scroller_disabled");
    private static final String[] SLOT_LABELS = {"input", "fuel", "output", "blueprint", "template", "copy_base"};

    private final List<ItemStack> previews;
    private int firstRow;
    private boolean draggingScroll, hasBackground;

    public LatheScreen(LatheMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, WIDTH, HEIGHT);
        previews = menu.recipes().stream().map(entry -> entry.recipe().result().create()).toList();
        inventoryLabelX = 28;
        inventoryLabelY = 101;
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

    @Override protected void init() {
        super.init();
        hasBackground = minecraft.getResourceManager().getResource(BACKGROUND).isPresent();
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        if (hasBackground) {
            g.blit(RenderPipelines.GUI_TEXTURED, BACKGROUND, leftPos, topPos, 0, 0, WIDTH, HEIGHT, WIDTH, HEIGHT);
        } else {
            g.fill(leftPos, topPos, leftPos + WIDTH, topPos + HEIGHT, 0xff2b2b2b);
            g.fill(leftPos + 1, topPos + 1, leftPos + WIDTH - 2, topPos + HEIGHT - 2, 0xffeeeeee);
            g.fill(leftPos + 3, topPos + 3, leftPos + WIDTH - 3, topPos + HEIGHT - 3, 0xffc6c6c6);
            for (var slot : menu.slots) {
                g.blitSprite(RenderPipelines.GUI_TEXTURED, SLOT, leftPos + slot.x - 1, topPos + slot.y - 1, 18, 18);
            }
        }
        int start = firstRow * COLUMNS;
        int end = Math.min(menu.recipes().size(), start + COLUMNS * ROWS);
        int hovered = recipeAt(mx, my);
        for (int i = start; i < end; i++) {
            int x = leftPos + LIST_X + (i - start) % COLUMNS * CELL;
            int y = topPos + LIST_Y + (i - start) / COLUMNS * CELL;
            var result = previews.get(i);
            var background = i == menu.selectedRecipeIndex() ? SELECTED : i == hovered ? HOVERED : RECIPE;
            g.blitSprite(RenderPipelines.GUI_TEXTURED, background, x, y, CELL, CELL);
            g.fakeItem(result, x + 1, y + 1);
            g.itemDecorations(font, result, x + 1, y + 1);
        }
        int scroll = maxFirstRow();
        int thumbY = scroll == 0 ? 0 : firstRow * (TRACK - THUMB) / scroll;
        g.fill(leftPos + SCROLL_X, topPos + LIST_Y, leftPos + SCROLL_X + 7, topPos + LIST_Y + TRACK, 0xff777777);
        g.blitSprite(RenderPipelines.GUI_TEXTURED, scroll == 0 ? DISABLED : SCROLLER,
                leftPos + SCROLL_X, topPos + LIST_Y + thumbY, 7, THUMB);
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        super.extractLabels(g, mx, my);
        for (int i = 0; i < SLOT_LABELS.length; i++) {
            var slot = menu.getSlot(i);
            var title = label(SLOT_LABELS[i]);
            g.text(font, title, slot.x + 8 - font.width(title) / 2, slot.y - 12, LABEL_COLOR, false);
        }
        if (menu.paused()) {
            g.text(font, label("paused"), 12, 89, LABEL_COLOR, false);
        } else {
            int filled = menu.progress() * 106 / LatheBlockEntity.WORK_TICKS;
            g.fill(12, 91, 118, 95, 0xff717171);
            g.fill(12, 91, 12 + filled, 95, 0xff507e53);
        }
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        int index = recipeAt(mx, my);
        if (index < 0 || !menu.getCarried().isEmpty()) return;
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
        if (event.button() == 0) {
            int recipe = recipeAt(event.x(), event.y());
            if (recipe >= 0 && minecraft.gameMode != null) {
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
        double fraction = (y - topPos - LIST_Y - THUMB / 2.0) / (TRACK - THUMB);
        firstRow = (int) Math.round(Mth.clamp(fraction, 0, 1) * maxFirstRow());
    }

    private boolean inRecipeList(double x, double y) {
        return x >= leftPos + LIST_X && x < leftPos + SCROLL_X + 7
                && y >= topPos + LIST_Y && y < topPos + LIST_Y + TRACK;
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
    private static Identifier sprite(String name) { return Identifier.withDefaultNamespace("container/stonecutter/" + name); }
}
