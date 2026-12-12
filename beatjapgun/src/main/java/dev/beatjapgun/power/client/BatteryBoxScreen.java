package dev.beatjapgun.power.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.industry.client.PanelScreen;
import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.BatteryBoxBlockEntity;
import dev.beatjapgun.power.BatteryBoxMenu;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class BatteryBoxScreen extends PanelScreen<BatteryBoxMenu> {
    private static final int CAPACITY = BatteryBoxBlockEntity.CAPACITY;

    private BatteryBoxScreen(BatteryBoxMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, "battery_box");
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(BatteryBoxBlock.MENU.get(), BatteryBoxScreen::new);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        needle(g, 21, menu.energy(), CAPACITY);
        gauge(g, sprite("energy_fill"), 96, 47, 62, 24, menu.energy(), CAPACITY);
        icon(g, menu.redstoneLocked() ? "lock_locked" : "lock_open", 109, 107, 10, 10);
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        if (menu.damaged()) header(g, mx, my, Lamp.STOP, machine("damaged"));
        else if (menu.redstoneLocked()) header(g, mx, my, Lamp.WAIT, panel("locked"));
        else if (menu.energy() == 0) header(g, mx, my, Lamp.WAIT, panel("empty"));
        else if (menu.energy() == CAPACITY) header(g, mx, my, Lamp.IDLE, machine("full"));
        else header(g, mx, my, Lamp.RUN, panel("available"));
        centered(g, machine("charge", menu.energy() * 100 / CAPACITY), 44, 85, TEXT);
        centered(g, machine("amount", menu.energy(), CAPACITY), 127, 85, TEXT);
        var lock = fit(machine(menu.redstoneLocked() ? "locked" : "unlocked"), 47);
        g.text(font, lock, 168 - font.width(lock), inventoryLabelY, menu.redstoneLocked() ? ALERT : TEXT, false);
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(11, 31, 66, 64, mx, my) || isHovering(87, 31, 80, 64, mx, my)
                || isHovering(109, 107, 59, 10, mx, my)) {
            var state = machine(menu.damaged() ? "no_transfer" : menu.redstoneLocked() ? "charge_only" : "transfer");
            g.setComponentTooltipForNextFrame(font, List.of(machine("energy", menu.energy(), CAPACITY), state), mx, my);
        }
    }
}
