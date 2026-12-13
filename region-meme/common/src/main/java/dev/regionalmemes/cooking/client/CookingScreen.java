package dev.regionalmemes.cooking.client;

import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.CookingMenu;
import dev.regionalmemes.cooking.CookingRecipe.Technique;
import dev.regionalmemes.cooking.Kitchen;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

@EventBusSubscriber(modid = RegionalMemes.MOD_ID, value = Dist.CLIENT)
public final class CookingScreen extends AbstractContainerScreen<CookingMenu> {
    private static final Identifier WORKBENCH = Identifier.withDefaultNamespace("textures/gui/container/crafting_table.png");
    private static final Identifier SLOT = Identifier.withDefaultNamespace("container/slot");
    private static final int TEXT_COLOR = 0xFF404040;
    private static final int PER_PAGE = 6;
    private Button action;
    private Button collect;
    private int lastReady;
    private int page;

    public CookingScreen(CookingMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, 176, 183);
        inventoryLabelY = 90;
        page = menu.tabs().indexOf(menu.currentTab()) / PER_PAGE;
    }

    @SubscribeEvent
    public static void register(RegisterMenuScreensEvent event) {
        event.register(Kitchen.MENU.get(), CookingScreen::new);
    }

    @Override
    protected void init() {
        super.init();
        boolean paged = menu.tabs().size() > PER_PAGE;
        int startX = leftPos + (paged ? 18 : 4);
        if (paged) {
            pageButton(leftPos, -1, "‹", page > 0);
            pageButton(leftPos + 160, 1, "›", (page + 1) * PER_PAGE < menu.tabs().size());
        }
        for (int i = page * PER_PAGE; i < Math.min((page + 1) * PER_PAGE, menu.tabs().size()); i++) {
            var tab = menu.tabs().get(i);
            var pos = tab.pos();
            var name = Component.translatable("gui.regional_memes.cooking.tab", tab.block().getName(), pos.getX(), pos.getY(), pos.getZ());
            int index = i;
            var builder = Button.builder(name, b -> send(CookingMenu.tabButton(index)))
                    .bounds(startX + 23 * (i % PER_PAGE), topPos - 21, 23, 22).tooltip(Tooltip.create(name));
            var widget = addRenderableWidget(new UtensilTab(builder, new ItemStack(tab.block()), index));
            widget.active = !tab.equals(menu.currentTab());
        }
        var id = BuiltInRegistries.BLOCK.getKey(menu.currentTab().block());
        var guide = Component.translatable("guide.regional_memes." + id.getPath());
        addRenderableWidget(Button.builder(Component.literal("?"), button -> {
            if (minecraft.player != null) minecraft.player.sendSystemMessage(guide);
        }).bounds(leftPos + 154, topPos + 3, 15, 13).tooltip(Tooltip.create(guide)).build());
        action = addRenderableWidget(Button.builder(actionLabel(), button -> send(CookingMenu.START))
                .bounds(actionX(), topPos + 62, 68, 18).build());
        action.active = menu.canStart();
        collect = addRenderableWidget(Button.builder(Component.empty(), b -> send(CookingMenu.COLLECT))
                .bounds(leftPos + 95, topPos + 84, 73, 14).tooltip(Tooltip.create(label("collect_help"))).build());
        lastReady = -1;
        updateCollection();
    }

    private void updateCollection() {
        collect.visible = menu.assembled();
        int ready = menu.readyCount();
        if (lastReady != ready) {
            lastReady = ready;
            collect.active = ready > 0;
            collect.setMessage(Component.translatable("gui.regional_memes.cooking.collect", ready));
        }
    }

    private void pageButton(int x, int delta, String glyph, boolean enabled) {
        var button = addRenderableWidget(Button.builder(Component.literal(glyph), b -> {
            page += delta;
            rebuildWidgets();
        }).bounds(x, topPos - 20, 16, 20).build());
        button.active = enabled;
    }

    private Component actionLabel() {
        if (menu.missingCondition() == 1) return label("needs_heat");
        if (menu.missingCondition() == 2) return label("needs_smoke");
        if (menu.missingCondition() == 4) return label("needs_air");
        if (menu.missingCondition() == 3) return label("needs_water");
        String key = menu.action() == Technique.PLATE ? "plate" : menu.action().getSerializedName();
        return label(menu.working() ? key + "_working" : key);
    }

    private int actionX() {
        return leftPos + (menu.getSlot(CookingMenu.RETURN_SLOT).isActive() ? 96 : 54);
    }

    private static Component label(String key) {
        return Component.translatable("gui.regional_memes.cooking." + key);
    }

    private void send(int button) {
        if (minecraft.gameMode != null) minecraft.gameMode.handleInventoryButtonClick(menu.containerId, button);
    }

    @Override
    protected boolean hasClickedOutside(double x, double y, int left, int top) {
        if (x >= left && x < left + imageWidth && y >= top - 21 && y < top) return false;
        return super.hasClickedOutside(x, y, left, top);
    }

    @Override
    protected void containerTick() {
        super.containerTick();
        action.active = menu.canStart();
        action.setX(actionX());
        action.setMessage(actionLabel());
        updateCollection();
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor g, int mouseX, int mouseY, float partialTick) {
        super.extractBackground(g, mouseX, mouseY, partialTick);
        var pipeline = RenderPipelines.GUI_TEXTURED;
        g.blit(pipeline, WORKBENCH, leftPos, topPos, 0, 0, imageWidth, 16, 256, 256);
        g.blit(pipeline, WORKBENCH, leftPos, topPos + 16, 0, 15, imageWidth, 71, imageWidth, 1, 256, 256);
        g.blit(pipeline, WORKBENCH, leftPos, topPos + 87, 0, 70, imageWidth, 96, 256, 256);
        for (int i = 0; i < CookingMenu.UTENSIL_SLOTS; i++) {
            var slot = menu.getSlot(i);
            if (!slot.isActive()) continue;
            if (i == CookingMenu.RESULT_SLOT) {
                g.blit(pipeline, WORKBENCH, leftPos + slot.x - 5, topPos + slot.y - 5, 119, 30, 26, 26, 256, 256);
            } else {
                g.blitSprite(pipeline, SLOT, leftPos + slot.x - 1, topPos + slot.y - 1, 18, 18);
            }
        }
        g.blit(pipeline, WORKBENCH, leftPos + 104, topPos + 34, 90, 35, 22, 15, 256, 256);
        if (menu.working()) {
            g.fill(leftPos + 103, topPos + 51, leftPos + 126, topPos + 54, 0xFF797979);
            g.fill(leftPos + 104, topPos + 52, leftPos + 104 + menu.progress(21), topPos + 53, 0xFFF6F6F6);
        }
    }

    @Override
    protected void extractLabels(GuiGraphicsExtractor graphics, int mouseX, int mouseY) {
        super.extractLabels(graphics, mouseX, mouseY);
        var method = menu.action();
        slotLabel(graphics, method.primaryLabel, 0);
        if (menu.getSlot(1).isActive()) {
            slotLabel(graphics, method.secondaryLabel, 1);
            graphics.text(font, "+", 57, 37, TEXT_COLOR, false);
        }
        slotLabel(graphics, method.resultLabel, CookingMenu.RESULT_SLOT);
        if (menu.getSlot(CookingMenu.RETURN_SLOT).isActive()) {
            graphics.text(font, label("returns"), 48, 67, TEXT_COLOR, false);
        }
    }

    private void slotLabel(GuiGraphicsExtractor g, String key, int index) {
        var text = label(key);
        g.text(font, text, menu.getSlot(index).x + 8 - font.width(text) / 2, 19, TEXT_COLOR, false);
    }

    private final class UtensilTab extends Button.Plain {
        private final ItemStack icon;
        private final int index;
        private final boolean selected;
        private int lastState = -1;

        UtensilTab(Builder builder, ItemStack icon, int index) {
            super(builder);
            this.icon = icon;
            this.index = index;
            this.selected = menu.tabs().get(index).equals(menu.currentTab());
        }

        @Override
        protected void extractContents(GuiGraphicsExtractor g, int mouseX, int mouseY, float partialTick) {
            extractDefaultSprite(g);
            g.item(icon, getX() + 4, getY() + 3);
            if (selected) g.fill(getX() + 3, getY() + 19, getX() + 20, getY() + 21, 0xFFEDEDED);
            int state = menu.stateAt(index);
            if (lastState != state) {
                lastState = state;
                String key = switch (state) {
                    case CookingMenu.READY -> "ready";
                    case CookingMenu.RUNNING -> "running";
                    case CookingMenu.PAUSED -> "paused";
                    default -> "idle";
                };
                setTooltip(Tooltip.create(getMessage().copy().append("\n").append(label(key))));
            }
            int lamp = switch (state) {
                case CookingMenu.READY -> 0xFF66F78C;
                case CookingMenu.RUNNING -> 0xFFFFC044;
                case CookingMenu.PAUSED -> 0xFFFF6460;
                default -> 0xFFADB3BD;
            };
            g.fill(getX() + 15, getY() + 2, getX() + 21, getY() + 8, 0xFF302C2B);
            g.fill(getX() + 16, getY() + 3, getX() + 20, getY() + 7, lamp);
        }
    }
}
