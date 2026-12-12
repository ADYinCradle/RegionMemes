package dev.beatjapgun.power.io;

import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.ropeway.RopewayBlock;
import dev.beatjapgun.power.ropeway.RopewayLines;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ComposterBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.capabilities.BlockCapabilityCache;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.item.VanillaContainerWrapper;
import net.neoforged.neoforge.transfer.item.WorldlyContainerWrapper;
import org.jspecify.annotations.Nullable;

/** Direct transfer availability or a station's role, never a receipt for a delivery. */
public enum TransferStatus {
    DISCONNECTED, UNLOADED, CLOSED, OTHER_CLOSED, DAMAGED, OTHER_DAMAGED, INPUTS, OUTPUTS,
    NO_OUTPUT, RESTRICTED, IDLE, REJECTED, BLOCKED, NO_MATCH, FULL, WAITING, IN, OUT, BOTH,
    LOADER_PAUSED, LOADER_COOLDOWN, LOADER_FULL, LOADER_BLOCKED, UNVERIFIED,
    ROPEWAY_PICKUP, ROPEWAY_DELIVERY, ROPEWAY_NEEDS_OUTPUT, ROPEWAY_NEEDS_INPUT;

    private static final Direction[] SIDES = Direction.values();

    public static TransferStatus[] inspect(ServerLevel level, BlockPos pos, MachineIO machine) {
        var result = new TransferStatus[SIDES.length];
        if (((BlockEntity) machine).getBlockState().getValue(PoweredMachineBlock.DAMAGED)) {
            java.util.Arrays.fill(result, DAMAGED);
            return result;
        }
        var routes = new Routes(result);
        for (var side : SIDES) result[side.get3DDataValue()] = routes.check(level, pos, machine, side);
        // A higher-priority opaque outlet might take the batch before the fallback.
        if (routes.bestRank != Integer.MAX_VALUE && routes.unknownRank < routes.bestRank)
            result[routes.destination] = result[routes.destination] == BOTH ? IN : UNVERIFIED;
        return result;
    }

    private static final class Routes {
        private final TransferStatus[] result;
        private int bestRank = Integer.MAX_VALUE, unknownRank = Integer.MAX_VALUE, destination;
        private boolean pulling;

        Routes(TransferStatus[] result) { this.result = result; }

        TransferStatus check(ServerLevel level, BlockPos pos, MachineIO local, Direction side) {
            var mode = local.itemFaces().mode(side);
            if (mode == FaceMode.OFF) return CLOSED;
            var next = pos.relative(side);
            var target = DirectTransfer.loadedNeighbor(level, next);
            if (target == null) return UNLOADED;
            var state = target.state();
            if (state.isAir()) return DISCONNECTED;
            if (state.is(RopewayBlock.STATION.get()) && state.getValue(RopewayBlock.FACING) == side)
                return station(level, next, local, mode);
            var face = side.getOpposite();
            var entity = level.getBlockEntity(next);
            var other = entity instanceof MachineIO machine ? machine : null;
            if (other != null) {
                if (state.getValue(PoweredMachineBlock.DAMAGED)) return OTHER_DAMAGED;
                var opposite = other.itemFaces().mode(face);
                if (opposite == FaceMode.OFF) return OTHER_CLOSED;
                if (!mode.canExtract() && !opposite.canExtract()) return INPUTS;
                if (!mode.canInsert() && !opposite.canInsert()) return OUTPUTS;
            }
            // Even reading an unopened loot container can generate its contents.
            if (unopened(level, target, entity)) return RESTRICTED;
            var port = level.getCapability(Capabilities.Item.BLOCK, next, state, entity, face);
            if (port == null) return DISCONNECTED;
            boolean send = mode.canExtract() && (other != null ? other.itemFaces().mode(face).canInsert()
                    : DirectTransfer.allows(state, face, false));
            boolean receive = mode.canInsert() && (other != null ? other.itemFaces().mode(face).canExtract()
                    : DirectTransfer.allows(state, face, true));
            if (!send && !receive) return RESTRICTED;

            var out = IDLE;
            if (send) {
                var slots = local.itemFaces().slots(FaceMode.OUTPUT);
                if (slots.length == 0) out = NO_OUTPUT;
                for (int i = 0; i < slots.length; i++) {
                    var stack = local.getItem(slots[i]);
                    if (stack.isEmpty() || !local.canTakeItemThroughFace(slots[i], stack, side)) continue;
                    var status = other != null ? input(other, face, stack)
                            : port instanceof BeltLoaderPort loader ? loader.inspect(stack)
                            : storage(port, entity, face, stack, state);
                    if (status == IN || status == UNVERIFIED) {
                        // Same priority as pushBlocked: all machines before storage, then slot and side order.
                        int rank = ((other != null ? 0 : slots.length) + i) * SIDES.length + side.get3DDataValue();
                        if (status == UNVERIFIED) {
                            unknownRank = Math.min(unknownRank, rank);
                            out = UNVERIFIED;
                        } else out = reserve(side, rank);
                        break;
                    }
                    out = status == FULL ? BLOCKED : status == NO_MATCH ? REJECTED : status;
                }
            }
            var in = IDLE;
            if (receive) {
                if (other != null) in = incoming(level, next, other, face, local);
                else {
                    for (int i = 0; i < port.size(); i++) {
                        var item = port.getResource(i);
                        if (item.isEmpty()) continue;
                        var stack = item.toStack();
                        if (port instanceof WorldlyContainerWrapper && entity instanceof WorldlyContainer container
                                && !container.canTakeItemThroughFace(container.getSlotsForFace(face)[i], stack, face)) continue;
                        var status = input(local, side, stack);
                        if (status == IN) {
                            in = pulling ? WAITING : IN;
                            pulling = true;
                            break;
                        }
                        if (in != FULL) in = status;
                    }
                }
            }
            if (in == IN) return out == OUT ? BOTH : IN;
            if (out == NO_OUTPUT && receive) return in;
            if (in == NO_OUTPUT && send) return out;
            return out == IDLE ? in : out;
        }

        private TransferStatus reserve(Direction side, int rank) {
            if (rank >= bestRank) return WAITING;
            if (bestRank != Integer.MAX_VALUE) result[destination] = result[destination] == BOTH ? IN : WAITING;
            bestRank = rank;
            destination = side.get3DDataValue();
            return OUT;
        }
    }

    // Stations use the machine's port independently of direct transfer priorities.
    private static TransferStatus station(ServerLevel level, BlockPos pos, MachineIO local, FaceMode mode) {
        var lines = level.getDataStorage().get(RopewayLines.TYPE);
        var line = lines == null ? null : lines.at(pos);
        if (line == null || !line.complete()) return DISCONNECTED;
        if (pos.equals(line.nodes().getFirst())) {
            if (local.itemFaces().slots(FaceMode.OUTPUT).length == 0) return NO_OUTPUT;
            return mode.canExtract() ? ROPEWAY_PICKUP : ROPEWAY_NEEDS_OUTPUT;
        }
        return mode.canInsert() ? ROPEWAY_DELIVERY : ROPEWAY_NEEDS_INPUT;
    }

    private static boolean unopened(ServerLevel level, DirectTransfer.Neighbor target, @Nullable BlockEntity entity) {
        return unopened(entity) || target.otherHalf() != null && unopened(level.getBlockEntity(target.otherHalf()));
    }

    private static boolean unopened(@Nullable BlockEntity entity) {
        return entity instanceof RandomizableContainer container && container.getLootTable() != null;
    }

    static TransferStatus outlet(BlockCapabilityCache<ResourceHandler<ItemResource>, Direction> front, ItemStack stack) {
        var level = front.level();
        var target = DirectTransfer.loadedNeighbor(level, front.pos());
        var face = front.context();
        if (target == null || !DirectTransfer.allows(target.state(), face, false)) return LOADER_BLOCKED;
        var entity = level.getBlockEntity(front.pos());
        if (unopened(level, target, entity)) return UNVERIFIED;
        var port = target.handler(front);
        if (port == null) return LOADER_BLOCKED;
        // Stop at one hop. A forwarding port's advertised capacity is not an insertion guarantee.
        if (!(port instanceof VanillaContainerWrapper || port instanceof WorldlyContainerWrapper
                || entity instanceof ConveyorBeltEntity || target.otherHalf() != null || target.state().is(Blocks.COMPOSTER)))
            return UNVERIFIED;
        var status = storage(port, entity, face, stack, target.state());
        return status == IN ? IN : status == FULL ? LOADER_FULL : LOADER_BLOCKED;
    }

    private static TransferStatus incoming(ServerLevel level, BlockPos pos, MachineIO source, Direction face, MachineIO local) {
        var slots = source.itemFaces().slots(FaceMode.OUTPUT);
        if (slots.length == 0) return NO_OUTPUT;
        var status = IDLE;
        for (int slot : slots) {
            var stack = source.getItem(slot);
            if (stack.isEmpty()) continue;
            for (var side : SIDES) {
                if (!source.canTakeItemThroughFace(slot, stack, side)) continue;
                if (side == face) {
                    status = input(local, side.getOpposite(), stack);
                    if (status == IN) return IN;
                } else {
                    var next = pos.relative(side);
                    if (DirectTransfer.loadedNeighbor(level, next) != null && level.getBlockEntity(next) instanceof MachineIO other
                            && DirectTransfer.room(other, side.getOpposite(), stack) > 0) return WAITING;
                }
            }
        }
        return status;
    }

    private static TransferStatus input(MachineIO machine, Direction side, ItemStack stack) {
        if (DirectTransfer.room(machine, side, stack) > 0) return IN;
        for (int slot : machine.getSlotsForFace(side)) {
            if (!machine.getItem(slot).isEmpty() && machine.canPlaceItemThroughFace(slot, stack, side)) return FULL;
        }
        return NO_MATCH;
    }

    private static TransferStatus storage(ResourceHandler<ItemResource> port, @Nullable BlockEntity entity,
            Direction face, ItemStack stack, BlockState state) {
        if (entity instanceof ConveyorBeltEntity belt) return belt.full() ? FULL : IN;
        if (state.is(Blocks.COMPOSTER)) {
            if (face != Direction.UP) return NO_MATCH;
            if (state.getValue(ComposterBlock.LEVEL) >= ComposterBlock.MAX_LEVEL) return FULL;
        }
        var item = ItemResource.of(stack);
        var status = NO_MATCH;
        for (int i = 0; i < port.size(); i++) {
            if (!port.isValid(i, item)) continue;
            if (port instanceof WorldlyContainerWrapper && entity instanceof WorldlyContainer container
                    && !container.canPlaceItemThroughFace(container.getSlotsForFace(face)[i], stack, face)) continue;
            var stored = port.getResource(i);
            if ((stored.isEmpty() || stored.equals(item)) && port.getAmountAsLong(i) < port.getCapacityAsLong(i, item)) return IN;
            status = FULL;
        }
        return status;
    }
}
