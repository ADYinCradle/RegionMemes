package dev.beatjapgun.power.io;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.neoforged.neoforge.capabilities.BlockCapabilityCache;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.item.ItemResource;
import org.jspecify.annotations.Nullable;

/** Keep these caches for the lifetime of the two station facings, never the resolved handlers. */
public final class RopewayPorts {
    private final BlockCapabilityCache<ResourceHandler<ItemResource>, Direction> source, target;

    public RopewayPorts(ServerLevel level, BlockPos start, Direction startFacing, BlockPos end, Direction endFacing) {
        source = behind(level, start, startFacing);
        target = behind(level, end, endFacing);
    }

    private static BlockCapabilityCache<ResourceHandler<ItemResource>, Direction> behind(
            ServerLevel level, BlockPos station, Direction facing) {
        return BlockCapabilityCache.create(Capabilities.Item.BLOCK, level, station.relative(facing.getOpposite()), facing);
    }

    public @Nullable ResourceHandler<ItemResource> source() {
        var neighbor = DirectTransfer.loadedNeighbor(source.level(), source.pos());
        if (neighbor == null || neighbor.state().getBlock() instanceof ConveyorBeltBlock) return null;
        return neighbor.handler(source);
    }

    public @Nullable ResourceHandler<ItemResource> target() {
        return DirectTransfer.handler(target, false);
    }
}
