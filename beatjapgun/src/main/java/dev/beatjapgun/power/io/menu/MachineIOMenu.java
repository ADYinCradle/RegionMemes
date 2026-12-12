package dev.beatjapgun.power.io.menu;

import dev.beatjapgun.power.io.FaceMode;
import dev.beatjapgun.power.io.ItemFaces;
import dev.beatjapgun.power.io.MachineIO;
import dev.beatjapgun.power.io.TransferStatus;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.level.block.entity.BlockEntity;
import org.jspecify.annotations.Nullable;

public abstract class MachineIOMenu extends AbstractContainerMenu {
    private static final Direction[] SIDES = Direction.values();
    private static final FaceMode[] MODES = FaceMode.values();
    // One base-five digit per world face, least significant first.
    private static final int[] WEIGHTS = {1, 5, 25, 125, 625, 3125};
    private static final int COMBINATIONS = 15625;
    private static final int SETTINGS = 4;
    // Three five-bit route codes per signed short. No neighbor inventory data.
    private static final int ROUTES = SETTINGS + 1, COUNT = ROUTES + 2;
    private static final TransferStatus[] STATUSES = TransferStatus.values();

    // Signed VarInts keep every non-negative recipe index available.
    private static final int NEXT = -100, PREVIOUS = -106, RESET = -112, PASTE = -200;
    public static final int RESET_ALL = -118;

    private final @Nullable BlockEntity target;
    private final ContainerData faceData;

    protected MachineIOMenu(MenuType<?> type, int id, @Nullable BlockEntity target) {
        super(type, id);
        this.target = target;
        faceData = target instanceof MachineIO machine ? new ContainerData() {
            private final long pos = target.getBlockPos().asLong();
            private final ItemFaces faces = machine.itemFaces();
            private long sampled = Long.MIN_VALUE;
            private int routes;

            @Override public int get(int index) {
                if (index < SETTINGS) return (short) (pos >>> (16 * index));
                if (index >= ROUTES) {
                    if (target.isRemoved() || !(target.getLevel() instanceof ServerLevel level)) return 0;
                    if (level.getGameTime() != sampled) {
                        sampled = level.getGameTime();
                        var status = TransferStatus.inspect(level, target.getBlockPos(), machine);
                        routes = 0;
                        for (int i = 0; i < status.length; i++) routes |= status[i].ordinal() << (5 * i);
                    }
                    return routes >> (15 * (index - ROUTES)) & 0x7fff;
                }
                // Zero means the client has not received the settings yet.
                int value = faces.hasFuel() ? COMBINATIONS + 1 : 1;
                for (var side : SIDES) value += faces.mode(side).ordinal() * WEIGHTS[side.get3DDataValue()];
                return value;
            }

            @Override public void set(int index, int value) {}
            @Override public int getCount() { return COUNT; }
        } : new SimpleContainerData(COUNT);
    }

    protected final void addFaceData() { addDataSlots(faceData); }

    public final TransferStatus transferStatus(Direction side) {
        int i = side.get3DDataValue();
        return STATUSES[faceData.get(ROUTES + i / 3) >> (5 * (i % 3)) & 31];
    }

    public record FaceSettings(BlockPos pos, boolean hasFuel, int modes) {
        public FaceMode mode(Direction side) { return unpack(modes, side); }
        public int pasteButton() { return PASTE - modes; }
    }

    public final @Nullable FaceSettings faceSettings() {
        int value = faceData.get(SETTINGS);
        if (value == 0) return null;
        long pos = 0;
        for (int i = 0; i < SETTINGS; i++) pos |= (faceData.get(i) & 0xffffL) << (16 * i);
        return new FaceSettings(BlockPos.of(pos), value > COMBINATIONS, (value - 1) % COMBINATIONS);
    }

    private static FaceMode unpack(int modes, Direction side) {
        return MODES[modes / WEIGHTS[side.get3DDataValue()] % MODES.length];
    }

    public static int cycleButton(Direction side, boolean reverse) {
        return (reverse ? PREVIOUS : NEXT) - side.get3DDataValue();
    }

    public static int resetButton(Direction side) { return RESET - side.get3DDataValue(); }

    @Override public boolean clickMenuButton(Player player, int button) {
        if (!(target instanceof MachineIO machine) || player.containerMenu != this
                || target.getLevel() != player.level() || target.isRemoved() || !stillValid(player)
                || !machine.canOpen(player) || !player.level().mayInteract(player, target.getBlockPos())) return false;
        var faces = machine.itemFaces();
        if (button <= NEXT && button > RESET) {
            boolean reverse = button <= PREVIOUS;
            faces.cycle(Direction.from3DDataValue((reverse ? PREVIOUS : NEXT) - button), reverse);
        } else if (button <= RESET && button > RESET_ALL) {
            var side = Direction.from3DDataValue(RESET - button);
            faces.set(side, faces.defaultMode(side));
        } else if (button == RESET_ALL) {
            for (var side : SIDES) faces.set(side, faces.defaultMode(side));
        } else if (button <= PASTE && button > PASTE - COMBINATIONS) {
            for (var side : SIDES) faces.set(side, unpack(PASTE - button, side));
        } else return false;
        return true;
    }
}
