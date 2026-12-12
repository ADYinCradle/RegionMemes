package dev.beatjapgun.industry;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.industry.client.PanelScreen;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class AmmoPressScreen extends PanelScreen<AmmoPressMenu> {
    private static final String[] GHOSTS = {"case_slot", "powder_slot", "lead_slot"};
    private final Button[] choices = new Button[AmmoPressBatch.VALUES.length];
    private Button press;
    private AmmoPressMenu.ManualState lastState;
    private AmmoPressBatch lastBatch;
    private boolean lastFull;

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(AmmoPressBlock.MENU.get(), AmmoPressScreen::new);
    }

    public AmmoPressScreen(AmmoPressMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, "ammo_press");
    }

    @Override protected void init() {
        super.init();
        for (var batch : AmmoPressBatch.VALUES) {
            int i = batch.ordinal();
            var icon = batch.result();
            choices[i] = addRenderableWidget(new PressButton(i, 44 + 20 * (i % 4), 44 + 19 * (i / 4), icon));
        }
        press = addRenderableWidget(new PressButton(AmmoPressMenu.PRESS, 130, 81, ItemStack.EMPTY));
        updateButtons();
        ioChanged();
    }

    @Override protected void ioChanged() {
        for (var choice : choices) choice.visible = !ioOpen();
        press.visible = !ioOpen();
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
        if (lastState != menu.manualState() || lastBatch != menu.batch() || lastFull != outputFull()) updateButtons();
    }

    private void updateButtons() {
        lastState = menu.manualState();
        lastBatch = menu.batch();
        lastFull = outputFull();
        for (var batch : AmmoPressBatch.VALUES) {
            var choice = choices[batch.ordinal()];
            choice.active = !menu.damaged();
            var tip = details(batch);
            if (menu.damaged()) tip = machine("damaged").copy().append("\n").append(tip);
            choice.setTooltip(Tooltip.create(tip));
        }
        press.active = lastState == AmmoPressMenu.ManualState.READY;
        press.setMessage(lastBatch.electricOnly ? label("motor") : Component.translatable("container.beatjapgun.ammo_press.press"));
        var reason = lastState == AmmoPressMenu.ManualState.AUTOMATIC ? machine("auto_only") : status();
        var tip = reason.copy();
        if (font.width(press.getMessage()) > 34) tip = press.getMessage().copy().append("\n").append(tip);
        press.setTooltip(Tooltip.create(tip.append("\n").append(details(lastBatch))));
    }

    private boolean outputFull() {
        var result = menu.getSlot(AmmoPressBlockEntity.OUTPUT).getItem();
        return !result.isEmpty() && result.getCount() == result.getMaxStackSize();
    }

    private int percent() { return menu.progress() * 100 / menu.batch().ticks(); }

    private Component status() {
        return switch (menu.manualState()) {
            case DAMAGED -> machine("damaged");
            case AUTOMATIC -> panel("cycle", percent());
            case REDSTONE -> panel("pulse");
            case COOLDOWN -> machine("cooldown");
            case BLOCKED -> panel("lack");
            case OUTPUT_FULL -> panel(outputFull() ? "blocked" : "unload");
            case NO_POWER -> machine("no_power");
            case READY -> machine("ready");
        };
    }

    private Component mode(AmmoPressBatch batch) {
        if (batch.electricOnly) return panel("powered", batch.fePerTick(), batch.ticks());
        return menu.energy() >= batch.fePerTick() ? Component.translatable("gui.beatjapgun.ammo_press.auto", menu.energy())
                : Component.translatable("gui.beatjapgun.ammo_press.manual");
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        var state = menu.manualState();
        var lamp = switch (state) {
            case DAMAGED, OUTPUT_FULL -> Lamp.STOP;
            case AUTOMATIC -> Lamp.RUN;
            case REDSTONE, COOLDOWN, READY -> Lamp.IDLE;
            case BLOCKED, NO_POWER -> Lamp.WAIT;
        };
        header(g, mx, my, lamp, status());
        centered(g, panel("feed"), 22, 32, state == AmmoPressMenu.ManualState.BLOCKED ? ALERT : TEXT);
        centered(g, panel("batches"), 84, 32, TEXT);
        centered(g, panel("product"), 149, 32, state == AmmoPressMenu.ManualState.OUTPUT_FULL ? ALERT : TEXT);

        var batch = menu.batch();
        var result = batch.result();
        var suffix = label("quantity", "", result.getCount());
        var caption = FormattedCharSequence.composite(fit(result.getHoverName(), 80 - font.width(suffix)),
                suffix.getVisualOrderText());
        g.text(font, caption, 84 - font.width(caption) / 2, 87, TEXT, false);
        var mode = mode(batch);
        var line = fit(batch.electricOnly && font.width(mode) > 83 ? panel("rate", batch.fePerTick()) : mode, 83);
        g.text(font, line, 168 - font.width(line), inventoryLabelY, state == AmmoPressMenu.ManualState.NO_POWER ? ALERT : TEXT, false);

        for (int i = 0; i < batch.inputs.size(); i++) {
            var input = batch.inputs.get(i);
            var slot = menu.getSlot(i);
            int cost = input.cost(slot.getItem());
            boolean missing = cost == 0 || slot.getItem().getCount() < cost;
            if (state == AmmoPressMenu.ManualState.BLOCKED && missing)
                g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_slot"), slot.x - 2, slot.y - 2, 20, 20);
            if (cost == 0 && input.choices().length > 1) continue;
            var count = Integer.toString(cost > 0 ? cost : input.choices()[0].count());
            g.text(font, count, 18 - font.width(count), slot.y + 4, missing ? ALERT : TEXT, false);
        }
    }

    @Override protected @Nullable Component slotHint(int index) {
        if (index == AmmoPressBlockEntity.OUTPUT) return product(menu.batch());
        if (index > AmmoPressBlockEntity.OUTPUT) return null;
        var inputs = menu.batch().inputs;
        return index < inputs.size() ? requirement(inputs.get(index)) : label("unused");
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        var batch = menu.batch();
        if (isHovering(44, 87, 80, 9, mx, my))
            g.setTooltipForNextFrame(font, font.split(details(batch), Math.min(220, width / 2 - 18)), mx, my);
        else if (isHovering(131, 70, 36, 9, mx, my) || isHovering(43, 107, 125, 10, mx, my))
            g.setComponentTooltipForNextFrame(font, List.of(mode(batch), machine("progress", percent()),
                    machine("energy", menu.energy(), AmmoPressBatch.capacity()), power(batch)), mx, my);
    }

    private void bar(GuiGraphicsExtractor g, String name, int x, int y, int width, int value, int total) {
        int filled = Math.ceilDiv(width * Math.clamp(value, 0, total), total);
        if (filled > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite(name), width, 5, 0, 0, leftPos + x, topPos + y, filled, 5);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        var state = menu.manualState();
        var batch = menu.batch();
        bar(g, state == AmmoPressMenu.ManualState.AUTOMATIC ? "progress" : "progress_stopped", 132, 72, 34, menu.progress(), batch.ticks());
        bar(g, "energy_fill", 53, 110, 29, menu.energy(), AmmoPressBatch.capacity());
        if (state == AmmoPressMenu.ManualState.NO_POWER) icon(g, "alert_gauge", 51, 108, 33, 9);
        if (state == AmmoPressMenu.ManualState.OUTPUT_FULL) icon(g, "alert_output", 135, 41, 28, 28);
        if (!menu.getSlot(AmmoPressBlockEntity.OUTPUT).hasItem()) icon(g, "output_slot", 141, 47, 16, 16);
        for (int i = 0; i < GHOSTS.length; i++) {
            var slot = menu.getSlot(i);
            if (slot.hasItem()) continue;
            if (!batch.electricOnly) {
                icon(g, GHOSTS[i], slot.x, slot.y, 16, 16);
            } else if (i < batch.inputs.size()) {
                var cost = batch.inputs.get(i).choices()[0];
                int x = leftPos + slot.x, y = topPos + slot.y;
                g.fakeItem(cost.material().preview.get(), x, y);
                g.fill(x, y, x + 16, y + 16, 0x888b8b8b);
            } else icon(g, "unused_slot", slot.x, slot.y, 16, 16);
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
            boolean focus = isHoveredOrFocused();
            if (!icon.isEmpty()) {
                String texture = !active ? "button_disabled" : menu.selection() == index ? "button_selected"
                        : focus ? "button_highlighted" : "button";
                g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite(texture), getX(), getY(), getWidth(), getHeight());
                g.fakeItem(icon, getX() + 2, getY() + 1);
                return;
            }
            String texture = !active ? "press_disabled" : focus ? "press_highlighted" : "press";
            g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite(texture), getX(), getY(), getWidth(), getHeight());
            // Inactive buttons supply their own gray text style.
            var text = fit(getMessage().plainCopy(), 34);
            int color = !active ? 0xffefeee1 : focus ? 0xff342516 : 0xfffff5d5;
            g.text(font, text, getX() + 19 - font.width(text) / 2, getY() + 4, color, false);
        }
    }
}
