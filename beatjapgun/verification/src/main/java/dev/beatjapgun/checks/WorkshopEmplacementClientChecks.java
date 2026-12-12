package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.client.WorkshopScreen;
import java.util.Collections;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.components.Button;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

final class WorkshopEmplacementClientChecks {
    private static List<ItemStack> samples;

    static void arrange(Minecraft client) {
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var inv = server.getPlayerList().getPlayer(id).getInventory();
            samples = List.copyOf(inv.getNonEquipmentItems());
            Collections.fill(inv.getNonEquipmentItems(), ItemStack.EMPTY);
            inv.setItem(9, Armory.GUN_BARREL.toStack(2));
            inv.setItem(10, Armory.STEEL_INGOT.toStack(10));
            inv.setItem(11, new ItemStack(Items.REDSTONE, 4));
            inv.setItem(12, new ItemStack(Items.IRON_INGOT, 5));
        });
        client.getWindow().setWindowed(656, 500);
    }

    static void check(WorkshopScreen screen) {
        var buttons = screen.children().stream().filter(c -> c instanceof Button b && b.visible
                && b.getMessage().getString().equals("制作 1 件")).map(c -> (Button)c).toList();
        if (buttons.size() != 3 || !buttons.getFirst().active || buttons.stream().skip(1).anyMatch(b -> b.active))
            throw new AssertionError("Only the first of the three Chinese kit buttons should be enabled");
    }

    static void restore(Minecraft client) {
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> Collections.copy(server.getPlayerList().getPlayer(id).getInventory().getNonEquipmentItems(), samples));
        client.getWindow().setWindowed(1280, 720);
    }
}
