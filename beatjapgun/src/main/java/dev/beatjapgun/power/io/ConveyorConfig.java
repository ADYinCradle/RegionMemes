package dev.beatjapgun.power.io;

import dev.beatjapgun.power.PowerGrid;
import dev.beatjapgun.power.io.ConveyorBeltBlock.Speed;
import java.util.Arrays;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.common.ModConfigSpec;

record ConveyorConfig(int lineCost, int unpoweredStep, int poweredStep, int loaderInterval) {
    static volatile ConveyorConfig current;

    static void register(IEventBus bus, ModContainer container) {
        var builder = new ModConfigSpec.Builder();
        var cost = builder.comment("FE per tick for one connected conveyor line at fast speed.")
                .defineInRange("line_fe_per_tick", 1, 1, PowerGrid.TRANSFER_LIMIT);
        // The spec also tests null for missing keys in older files.
        var speeds = Arrays.asList(2, 4, 6, 8, 10);
        var unpowered = builder.comment("Unpowered speed in blocks per second: 2, 4, 6, 8 or 10.")
                .defineInList("unpowered_blocks_per_second", 4, speeds);
        var powered = builder.comment("Powered speed in blocks per second: 2, 4, 6, 8 or 10. At least the unpowered speed.")
                .defineInList("powered_blocks_per_second", 8, speeds);
        var interval = builder.comment("Ticks between transfers per belt loader, shared by pushes and pulls.")
                .defineInRange("loader_interval_ticks", 10, 1, 1200);
        var spec = builder.build();
        bus.addListener((ModConfigEvent event) -> {
            if (event.getConfig().getSpec() != spec || event.getConfig().getLoadedConfig() == null) return;
            // Ten progress units per block, twenty ticks per second.
            int normal = unpowered.get();
            current = new ConveyorConfig(cost.get(), normal / 2, Math.max(normal, powered.get()) / 2, interval.get());
        });
        container.registerConfig(ModConfig.Type.SYNCED, spec, "beatjapgun-conveyor-server.toml");
    }

    int step(Speed speed) {
        return switch (speed) {
            case STOPPED -> 0;
            case NORMAL -> unpoweredStep;
            case FAST -> poweredStep;
        };
    }
}
