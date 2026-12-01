package dev.regionalmemes.humor;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.GlobalPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.ChatType;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundDisguisedChatPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.properties.ChestType;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

public final class ZhumadianChest extends SavedData {
    private static final Identifier RULE = Humor.id("r02");
    private static final String MARKER = "regional_memes:ransom_chest";
    private static final ThreadLocal<ServerPlayer> DEPOSITOR = new ThreadLocal<>();
    private static final String LINE = "meme.regional_memes.r02.";
    private static final SavedDataType<ZhumadianChest> TYPE = new SavedDataType<>(Humor.id("ransom_chest"),
            () -> new ZhumadianChest(new CompoundTag()), CompoundTag.CODEC.xmap(ZhumadianChest::new, data -> data.state));

    private final CompoundTag state;

    private ZhumadianChest(CompoundTag state) { this.state = state; }

    static void register() { Meme.registerSpecial(Humor.id("ransom_chest"), ZhumadianChest::visit); }

    private static ZhumadianChest get(ServerLevel level) {
        return level.getServer().overworld().getDataStorage().computeIfAbsent(TYPE);
    }

    private static void visit(Meme.Context context) {
        var level = context.level();
        var data = get(level);
        if (data.target(level, false) != null) return;
        var center = context.village().center();
        for (var offset : BlockPos.spiralAround(BlockPos.ZERO, 8, Direction.EAST, Direction.SOUTH)) {
            var column = center.offset(offset.getX() * 2, 0, offset.getZ() * 2);
            if (!context.village().contains(column, 0) || !Decoration.loaded(level, column)) continue;
            var pos = column.atY(level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, column.getX(), column.getZ()));
            var base = level.getBlockState(pos.below());
            if ((!base.is(Blocks.GRASS_BLOCK) && !base.is(Blocks.DIRT_PATH)) || !level.isEmptyBlock(pos)
                    || !level.isEmptyBlock(pos.above()) || !isolated(level, pos)) continue;
            if (!level.setBlock(pos, Blocks.CHEST.defaultBlockState(), Block.UPDATE_ALL)
                    || !(level.getBlockEntity(pos) instanceof ChestBlockEntity chest)) continue;
            HumorItems.nameChest(chest, LINE + "chest");
            chest.getPersistentData().putBoolean(MARKER, true);
            data.state.store("target", GlobalPos.CODEC, GlobalPos.of(level.dimension(), pos));
            data.setDirty();
            chest.setChanged();
            return;
        }
    }

    private static boolean isolated(ServerLevel level, BlockPos pos) {
        for (var direction : Direction.Plane.HORIZONTAL) {
            var neighbor = pos.relative(direction);
            if (!Decoration.loaded(level, neighbor) || level.getBlockState(neighbor).getBlock() instanceof ChestBlock) return false;
        }
        return true;
    }

    private GlobalPos target(ServerLevel level, boolean requireEmpty) {
        var target = state.read("target", GlobalPos.CODEC).orElse(null);
        if (target == null) return null;
        var destination = level.getServer().getLevel(target.dimension());
        if (destination == null) return null;
        if (!Decoration.loaded(destination, target.pos())) return target;
        return destination.getBlockEntity(target.pos()) instanceof ChestBlockEntity chest && marked(chest)
                && (!requireEmpty || chest.isEmpty()) ? target : null;
    }

    private static boolean marked(ChestBlockEntity chest) {
        return chest.getPersistentData().getBooleanOr(MARKER, false)
                && chest.getBlockState().getValue(ChestBlock.TYPE) == ChestType.SINGLE;
    }

    static void tick(ServerLevel level) {
        if (level != level.getServer().overworld() || !Humor.active(RULE)) return;
        long day = MemeEvents.day(level);
        var data = get(level);
        if (data.state.getLongOr("sent", Long.MIN_VALUE) >= day) return;
        var online = level.getServer().getPlayerList().getPlayers().stream()
                .filter(player -> player.isAlive() && !player.hasDisconnected()).toList();
        if (online.size() < 2) return;
        var target = data.target(level, true);
        if (target == null) return;
        var random = level.getRandom();
        int recipient = random.nextInt(online.size());
        int sender = random.nextInt(online.size() - 1);
        var name = online.get(sender < recipient ? sender : sender + 1).getDisplayName().getString();
        var pos = target.pos();
        var player = online.get(recipient);
        whisper(player, name, Component.translatable(LINE + "ask", pos.getX(), pos.getY(), pos.getZ()));
        data.state.putLong("sent", day);
        var inbox = data.state.getCompoundOrEmpty("inbox");
        inbox.putString(player.getStringUUID(), name);
        data.state.put("inbox", inbox);
        data.setDirty();
    }

    public static void changed(BlockEntity blockEntity) {
        if (!(blockEntity instanceof ChestBlockEntity chest) || !marked(chest)
                || !(chest.getLevel() instanceof ServerLevel level)) return;
        if (!Humor.active(RULE)) {
            if (!chest.isEmpty()) chest.getPersistentData().remove(MARKER);
            return;
        }
        var data = get(level);
        var target = data.state.read("target", GlobalPos.CODEC).orElse(null);
        if (target == null || !level.dimension().equals(target.dimension()) || !chest.getBlockPos().equals(target.pos())) return;
        boolean deposited = false;
        for (int slot = 0; slot < chest.getContainerSize(); slot++) deposited |= !chest.removeItemNoUpdate(slot).isEmpty();
        if (!deposited) return;
        var player = DEPOSITOR.get();
        if (player == null || !(player.containerMenu instanceof ChestMenu menu) || menu.getContainer() != chest) return;
        var inbox = data.state.getCompoundOrEmpty("inbox");
        String sender = inbox.getStringOr(player.getStringUUID(), "");
        if (sender.isEmpty()) return;
        whisper(player, sender, Component.translatable(LINE + "received"));
        inbox.remove(player.getStringUUID());
        data.setDirty();
    }

    public static void onClick(AbstractContainerMenu menu, Player player, Runnable click) {
        if (!(menu instanceof ChestMenu chestMenu) || !(chestMenu.getContainer() instanceof ChestBlockEntity chest)
                || !(player instanceof ServerPlayer server) || !marked(chest)) {
            click.run();
            return;
        }
        var previous = DEPOSITOR.get();
        DEPOSITOR.set(server);
        try {
            click.run();
        } finally {
            if (previous == null) DEPOSITOR.remove();
            else DEPOSITOR.set(previous);
        }
    }

    private static void whisper(ServerPlayer player, String sender, Component message) {
        var type = ChatType.bind(ChatType.MSG_COMMAND_INCOMING, player.registryAccess(), Component.literal(sender + "　"));
        player.connection.send(new ClientboundDisguisedChatPacket(message, type));
    }
}
