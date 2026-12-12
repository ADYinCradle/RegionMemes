package dev.beatjapgun.power;

import java.util.function.IntSupplier;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import org.jspecify.annotations.Nullable;

public final class MachineSabotage {
    // BattleDemolition queries the live priority first and invokes the action only after protection checks.
    private static final BlockCapability<IntSupplier, @Nullable Void> PRIORITY = BlockCapability.createVoid(
            Identifier.fromNamespaceAndPath("beatjap", "sabotage_priority"), IntSupplier.class);
    private static final BlockCapability<Runnable, @Nullable Void> SABOTAGE = BlockCapability.createVoid(
            Identifier.fromNamespaceAndPath("beatjap", "sabotage"), Runnable.class);

    private MachineSabotage() {}

    public static void register(RegisterCapabilitiesEvent event, BlockEntityType<?> type) {
        event.registerBlockEntity(PRIORITY, type, (entity, unused) -> () -> priority(entity));
        event.registerBlockEntity(SABOTAGE, type, (entity, unused) -> entity.getLevel() instanceof ServerLevel level
                ? () -> damage(level, entity) : null);
    }

    private static int priority(BlockEntity entity) {
        if (entity instanceof WirePostBlockEntity post) return post.links().isEmpty() ? 0 : 2;
        if (entity.getBlockState().getValue(PoweredMachineBlock.DAMAGED)) return 0;
        return entity instanceof PoweredMachineBlockEntity machine
                && machine.energyRole() != PoweredMachineBlockEntity.EnergyRole.CONSUMER ? 2 : 1;
    }

    private static void damage(ServerLevel level, BlockEntity entity) {
        if (entity instanceof WirePostBlockEntity) PowerGrid.disconnectWires(level, entity.getBlockPos());
        else PoweredMachineBlock.setDamaged(level, entity.getBlockPos(), true);
    }
}
