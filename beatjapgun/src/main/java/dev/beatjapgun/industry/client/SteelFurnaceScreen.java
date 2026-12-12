package dev.beatjapgun.industry.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.SteelFurnaceMenu;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import org.jspecify.annotations.Nullable;

import static dev.beatjapgun.industry.SteelFurnaceBlockEntity.*;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class SteelFurnaceScreen extends PanelScreen<SteelFurnaceMenu> {
    private static final TagKey<Item> ZINC = TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", "ingots/zinc"));
    private final boolean noZinc;

    private enum Status {
        DAMAGED(Lamp.STOP, machine("damaged")), WORKING(Lamp.RUN, machine("working")), IDLE(Lamp.IDLE, panel("idle")),
        LACK(Lamp.WAIT, panel("lack")), INPUTS(Lamp.WAIT, machine("check_inputs")), NO_FUEL(Lamp.WAIT, machine("no_fuel")),
        FULL(Lamp.STOP, panel("blocked")), UNLOAD(Lamp.STOP, panel("unload"));

        final Lamp lamp;
        final Component label;

        Status(Lamp lamp, Component label) {
            this.lamp = lamp;
            this.label = label;
        }
    }

    public SteelFurnaceScreen(SteelFurnaceMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, "steel_furnace");
        noZinc = !BuiltInRegistries.ITEM.getTagOrEmpty(ZINC).iterator().hasNext();
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(SteelFurnaceBlock.MENU.get(), SteelFurnaceScreen::new);
    }

    private Status status() {
        if (menu.damaged()) return Status.DAMAGED;
        if (menu.working()) return Status.WORKING;
        if (!menu.hasRecipe()) {
            boolean left = menu.getSlot(INPUT_LEFT).hasItem(), right = menu.getSlot(INPUT_RIGHT).hasItem();
            if (!left && !right) return Status.IDLE;
            return left && right ? Status.INPUTS : Status.LACK;
        }
        var output = menu.getSlot(OUTPUT).getItem();
        if (output.isEmpty()) return Status.NO_FUEL;
        if (output.getCount() == output.getMaxStackSize()) return Status.FULL;
        if (menu.heat() == 0 && !menu.getSlot(FUEL).getItem().has(DataComponents.COOKING_FUEL)) return Status.NO_FUEL;
        return Status.UNLOAD;
    }

    private Component progress() { return machine("progress", menu.progressPercent()); }
    private Component heat() { return machine("heat", menu.heatPercent()); }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        var state = status();
        header(g, mx, my, state.lamp, state.label);
        boolean inputs = state == Status.LACK || state == Status.INPUTS;
        boolean blocked = state == Status.FULL || state == Status.UNLOAD;
        centered(g, panel("material"), 29, 32, inputs ? ALERT : TEXT);
        centered(g, panel("fuel"), 76, 32, state == Status.NO_FUEL ? ALERT : TEXT);
        centered(g, panel("product"), 149, 32, blocked ? ALERT : TEXT);
        var order = fit(panel("any_order"), 45);
        g.text(font, order, 29 - font.width(order) / 2, 83, 0xff585f57, false);
        centered(g, progress(), 131, 83, TEXT);
        var info = noZinc ? Component.translatable("gui.beatjapgun.steel_furnace.no_zinc") : heat();
        var line = fit(info, 122);
        g.text(font, line, 168 - font.width(line), inventoryLabelY, TEXT, false);
        if (blocked) g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_output"), 135, 47, 28, 28);
        if (state == Status.NO_FUEL) g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_slot"), 66, 71, 20, 20);
        if (inputs) for (int i = INPUT_LEFT; i <= INPUT_RIGHT; i++) {
            var slot = menu.getSlot(i);
            if (!slot.hasItem() || state == Status.INPUTS)
                g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_slot"), slot.x - 2, slot.y - 2, 20, 20);
        }
    }

    @Override protected @Nullable Component slotHint(int index) {
        return switch (index) {
            case INPUT_LEFT, INPUT_RIGHT -> machine("smelting_input");
            case FUEL -> machine("fuel");
            case OUTPUT -> machine("output");
            default -> null;
        };
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(65, 46, 22, 20, mx, my)) g.setTooltipForNextFrame(font, heat(), mx, my);
        else if (isHovering(95, 53, 36, 16, mx, my) || isHovering(95, 83, 72, 9, mx, my))
            g.setComponentTooltipForNextFrame(font, List.of(progress(), heat()), mx, my);
        else if (isHovering(46, 108, 122, 9, mx, my) && !noZinc) g.setTooltipForNextFrame(font, heat(), mx, my);
        else if (isHovering(7, 83, 45, 9, mx, my) || isHovering(46, 108, 122, 9, mx, my)) {
            var tip = machine("smelting_input").copy().append("\n").append(Component.translatable("gui.beatjapgun.steel_furnace.steel"));
            if (noZinc) tip.append("\n").append(Component.translatable("gui.beatjapgun.steel_furnace.copper"));
            g.setTooltipForNextFrame(font, font.split(tip, Math.min(220, width / 2 - 18)), mx, my);
        }
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        for (int i = INPUT_LEFT; i <= OUTPUT; i++) {
            var slot = menu.getSlot(i);
            if (!slot.hasItem()) icon(g, i == OUTPUT ? "output_slot" : i == FUEL ? "coal_slot" : "input_slot", slot.x, slot.y, 16, 16);
        }
        int heat = Mth.ceil(menu.heat() * 14);
        if (heat > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("lit_progress"), 14, 14, 0, 14 - heat,
                leftPos + 69, topPos + 63 - heat, 14, heat);
        int progress = Mth.ceil(menu.progress() * 36);
        if (progress > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite(menu.working() ? "burn_progress" : "burn_stopped"),
                36, 16, 0, 0, leftPos + 95, topPos + 53, progress, 16);
    }
}
