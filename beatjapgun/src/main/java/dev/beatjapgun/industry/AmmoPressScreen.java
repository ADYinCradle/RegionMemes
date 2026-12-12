package dev.beatjapgun.industry;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.client.MachineScreen;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.ComponentRenderUtils;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class AmmoPressScreen extends MachineScreen<AmmoPressMenu> {
    private static final int WIDTH = 176, HEIGHT = 166;
    private static final Identifier BACKGROUND = Armory.id("textures/gui/container/ammo_press.png");
    private static final Identifier NORMAL = sprite("button"), HIGHLIGHTED = sprite("button_highlighted"),
            SELECTED = sprite("button_selected"), DISABLED = sprite("button_disabled");
    private static final Identifier[] GHOSTS = {sprite("case_slot"), sprite("powder_slot"), sprite("lead_slot")};
    private final Button[] choices = new Button[AmmoPressBatch.VALUES.length];
    private Button press;
    private AmmoPressMenu.ManualState lastState;
    private AmmoPressBatch lastBatch;

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(AmmoPressBlock.MENU.get(), AmmoPressScreen::new);
    }

    public AmmoPressScreen(AmmoPressMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
    }

    @Override protected void init() {
        super.init();
        for (var batch : AmmoPressBatch.VALUES) {
            int i = batch.ordinal();
            var icon = batch.result();
            choices[i] = addRenderableWidget(new PressButton(i, 44 + 20 * (i % 4), 17 + 19 * (i / 4), icon));
        }
        press = addRenderableWidget(new PressButton(AmmoPressMenu.PRESS, 133, 53, ItemStack.EMPTY));
        updateButtons();
    }

    private static MutableComponent label(String key, Object... args) {
        return Component.translatable("ammo_press.beatjapgun." + key, args);
    }

    private static Component requirement(AmmoPressBatch.Input input) {
        var line = Component.empty();
        for (int i = 0; i < input.choices().length; i++) {
            var cost = input.choices()[i];
            if (i > 0) line.append(label("or"));
            line.append(label("quantity", Component.translatable(cost.material().label), cost.count()));
        }
        return line;
    }

    private static MutableComponent product(AmmoPressBatch batch) {
        var result = batch.result();
        return label("quantity", result.getHoverName(), result.getCount());
    }

    private static Component power(AmmoPressBatch batch) {
        return label("power", batch.fePerTick(), batch.ticks());
    }

    private Component details(AmmoPressBatch batch) {
        var text = product(batch);
        for (var input : batch.inputs) text.append("\n").append(requirement(input));
        if (batch.electricOnly) text.append("\n").append(label("requires_power"));
        text.append("\n").append(power(batch));
        if (batch != menu.batch()) text.append("\n").append(label("switch"));
        return text;
    }

    @Override protected void containerTick() {
        super.containerTick();
        if (lastState != menu.manualState() || lastBatch != menu.batch()) updateButtons();
    }

    private void updateButtons() {
        lastState = menu.manualState();
        lastBatch = menu.batch();
        for (var batch : AmmoPressBatch.VALUES) {
            var choice = choices[batch.ordinal()];
            choice.active = !menu.damaged();
            choice.setTooltip(Tooltip.create(menu.damaged() ? machine("damaged") : details(batch)));
        }
        press.active = lastState == AmmoPressMenu.ManualState.READY;
        press.setMessage(lastBatch.electricOnly ? label("motor") : Component.translatable("container.beatjapgun.ammo_press.press"));
        var reason = lastState == AmmoPressMenu.ManualState.AUTOMATIC ? machine("auto_only") : status();
        press.setTooltip(Tooltip.create(reason.copy().append("\n").append(details(lastBatch))));
    }

    private Component status() {
        return switch (menu.manualState()) {
            case DAMAGED -> machine("damaged");
            case AUTOMATIC -> machine("progress", menu.progress() * 100 / menu.batch().ticks());
            case REDSTONE -> machine("pulse");
            case COOLDOWN -> machine("cooldown");
            case BLOCKED -> machine("check_inputs");
            case OUTPUT_FULL -> machine("clear_output");
            case NO_POWER -> machine("no_power");
            case READY -> machine("ready");
        };
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        labels(g, mx, my, status(), menu.damaged());
        var batch = menu.batch();
        var product = product(batch);
        var name = font.width(product) > 92 ? ComponentRenderUtils.clipText(product, font, 92) : product.getVisualOrderText();
        g.text(font, name, 84 - font.width(name) / 2, 59, INK, false);
        var mode = batch.electricOnly ? power(batch) : menu.energy() >= batch.fePerTick()
                ? Component.translatable("gui.beatjapgun.ammo_press.auto", menu.energy())
                : Component.translatable("gui.beatjapgun.ammo_press.manual");
        g.text(font, mode, 168 - font.width(mode), inventoryLabelY, INK, false);
        for (int i = 0; i < batch.inputs.size(); i++) {
            var input = batch.inputs.get(i);
            var slot = menu.getSlot(i);
            int cost = input.cost(slot.getItem());
            if (cost == 0 && input.choices().length > 1) continue;
            boolean enough = cost > 0 && slot.getItem().getCount() >= cost;
            var count = Integer.toString(cost > 0 ? cost : input.choices()[0].count());
            g.text(font, count, 15 - font.width(count), slot.y + 4, enough ? INK : WARNING, false);
        }
        int filled = menu.progress() * 24 / batch.ticks();
        g.fill(141, 47, 165, 50, 0xff717171);
        if (filled > 0) g.fill(141, 47, 141 + filled, 50,
                menu.manualState() == AmmoPressMenu.ManualState.AUTOMATIC ? 0xff507e53 : 0xffcca369);
    }

    @Override protected @Nullable Component slotHint(int index) {
        if (index == AmmoPressBlockEntity.OUTPUT) return product(menu.batch());
        if (index > AmmoPressBlockEntity.OUTPUT) return null;
        var inputs = menu.batch().inputs;
        return index < inputs.size() ? requirement(inputs.get(index)) : label("unused");
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(141, 46, 24, 6, mx, my) || isHovering(55, inventoryLabelY, 113, 9, mx, my))
            g.setComponentTooltipForNextFrame(font, List.of(machine("progress", menu.progress() * 100 / menu.batch().ticks()),
                    machine("energy", menu.energy(), AmmoPressBatch.capacity()), power(menu.batch())), mx, my);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mouseX, int mouseY, float partialTick) {
        super.extractBackground(g, mouseX, mouseY, partialTick);
        g.blit(RenderPipelines.GUI_TEXTURED, BACKGROUND, leftPos, topPos, 0, 0, WIDTH, HEIGHT, WIDTH, HEIGHT);
        for (int i = 0; i < GHOSTS.length; i++) {
            var slot = menu.getSlot(i);
            if (slot.hasItem()) continue;
            if (!menu.batch().electricOnly) {
                g.blitSprite(RenderPipelines.GUI_TEXTURED, GHOSTS[i], leftPos + slot.x, topPos + slot.y, 16, 16);
            } else if (i < menu.batch().inputs.size()) {
                var cost = menu.batch().inputs.get(i).choices()[0];
                int x = leftPos + slot.x, y = topPos + slot.y;
                g.fakeItem(cost.material().preview.get(), x, y);
                g.fill(x, y, x + 16, y + 16, 0x888b8b8b);
            } else {
                g.fill(leftPos + slot.x, topPos + slot.y, leftPos + slot.x + 16, topPos + slot.y + 16, 0xff666666);
            }
        }
    }

    private final class PressButton extends Button {
        private final int index;
        private final ItemStack icon;

        PressButton(int index, int x, int y, ItemStack icon) {
            super(leftPos + x, topPos + y, icon.isEmpty() ? 38 : 20, icon.isEmpty() ? 16 : 18, icon.getHoverName(), button -> {
                if (minecraft.gameMode != null) minecraft.gameMode.handleInventoryButtonClick(menu.containerId, index);
            }, DEFAULT_NARRATION);
            this.index = index;
            this.icon = icon;
        }

        @Override protected void extractContents(GuiGraphicsExtractor g, int mx, int my, float partial) {
            var texture = !active ? DISABLED : menu.selection() == index ? SELECTED
                    : isHoveredOrFocused() ? HIGHLIGHTED : NORMAL;
            g.blitSprite(RenderPipelines.GUI_TEXTURED, texture, getX(), getY(), getWidth(), getHeight());
            if (!icon.isEmpty()) {
                g.fakeItem(icon, getX() + 2, getY() + 1);
                return;
            }
            var text = font.width(getMessage()) > getWidth() - 4
                    ? ComponentRenderUtils.clipText(getMessage(), font, getWidth() - 4) : getMessage().getVisualOrderText();
            int x = getX() + (getWidth() - font.width(text)) / 2;
            g.text(font, text, x, getY() + (getHeight() - font.lineHeight) / 2, active ? -1 : 0xffb0b0b0, false);
        }
    }

    private static Identifier sprite(String name) { return Armory.id("container/ammo_press/" + name); }
}
