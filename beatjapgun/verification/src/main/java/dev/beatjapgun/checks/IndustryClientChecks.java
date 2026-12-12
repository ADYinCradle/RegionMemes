package dev.beatjapgun.checks;

import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.BatteryBoxBlockEntity;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.client.BatteryBoxScreen;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

final class IndustryClientChecks {
    private static BlockPos battery;

    static void language(Minecraft client, String code) {
        var languages = client.getLanguageManager();
        languages.setSelected(code);
        languages.onResourceManagerReload(client.getResourceManager());
    }

    static void openBattery(Minecraft client) {
        battery = client.player.blockPosition().west(3).south();
        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            level.setBlockAndUpdate(battery, BatteryBoxBlock.BLOCK.get().defaultBlockState());
            ProcessorChecks.charge((BatteryBoxBlockEntity) level.getBlockEntity(battery), BatteryBoxBlockEntity.CAPACITY);
            level.setBlockAndUpdate(battery.above(), Blocks.REDSTONE_BLOCK.defaultBlockState());
            level.getBlockState(battery).useWithoutItem(level, player,
                    new BlockHitResult(Vec3.atCenterOf(battery), Direction.EAST, battery, false));
        });
    }

    static void changeBattery(Minecraft client) {
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            var level = server.overworld();
            level.removeBlock(battery.above(), false);
            ProcessorChecks.charge((BatteryBoxBlockEntity) level.getBlockEntity(battery), 150_000);
            PoweredMachineBlock.setDamaged(level, battery, true);
        });
    }

    static void checkBattery(BatteryBoxScreen screen, boolean damaged) {
        var menu = screen.getMenu();
        if (menu.energy() != (damaged ? 150_000 : 200_000) || menu.damaged() != damaged || menu.redstoneLocked() == damaged)
            throw new AssertionError("Battery sync " + menu.energy() + " / " + menu.redstoneLocked() + " / " + menu.damaged());
    }

    static void checkChinese(BatteryBoxScreen screen) {
        if (!screen.getTitle().getString().equals("铅酸蓄电池组")
                || !Component.translatable("container.inventory").getString().equals("物品栏")
                || !Component.translatable("gui.beatjapgun.machine.charge", 100).getString().equals("储能 100%")
                || !Component.translatable("gui.beatjapgun.machine.generation", 15).getString().equals("每刻发电 15")
                || !Component.translatable("container.beatjapgun.processor.oil", 0, 1000).getString().contains("毫桶"))
            throw new AssertionError("Expected Chinese machine labels, units and inventory");
    }

    static void hover(Minecraft client, AbstractContainerScreen<?> screen, int x, int y) {
        var window = client.getWindow();
        client.mouseHandler.onMove(window.handle(),
                (screen.getLeftPos() + x) * (double) window.getScreenWidth() / window.getGuiScaledWidth(),
                (screen.getTopPos() + y) * (double) window.getScreenHeight() / window.getGuiScaledHeight(), 0, 0);
    }
}
