package dev.regionalmemes.cooking;

import dev.regionalmemes.cooking.FoodSourceBlock.Kind;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BiomeTags;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.Prediction;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class FoodSourceEntity extends BlockEntity implements SidedFoodContainer {
    private static final int INTERVAL = 20;
    private int elapsed;
    private final SimpleContainer inventory = new SimpleContainer(4) {
        @Override public void setChanged() {
            FoodSourceEntity.this.setChanged();
        }
    };

    public FoodSourceEntity(BlockPos pos, BlockState state) { super(FoodSources.SOURCE.get(), pos, state); }
    @Override public SimpleContainer storage() { return inventory; }
    boolean hasHarvest() { return !getItem(2).isEmpty() || !getItem(3).isEmpty(); }
    private Kind kind() { return ((FoodSourceBlock) getBlockState().getBlock()).kind; }
    private static Item modItem(String name) { return BuiltInRegistries.ITEM.getValue(Kitchen.id(name)); }

    @Override public boolean canPlaceItem(int slot, ItemStack stack) {
        return switch (kind()) {
            case HUTCH -> (slot == 0 && stack.is(modItem("rat"))) || (slot == 1 && stack.is(Items.WHEAT_SEEDS));
            case ROOTS -> slot == 0 && stack.is(modItem("cicada_egg_twig"));
            default -> false;
        };
    }

    void interact(Player player, ItemStack held) {
        for (int slot = 0; slot < 2; slot++) {
            if (held.isEmpty() || !canPlaceItem(slot, held)) continue;
            var stored = getItem(slot);
            int amount = Math.min(held.getCount(), held.getMaxStackSize() - stored.getCount());
            if (amount > 0 && (stored.isEmpty() || ItemStack.isSameItemSameComponents(stored, held))) {
                setItem(slot, held.copyWithCount(stored.getCount() + amount));
                held.consume(amount, player);
            }
            return;
        }
        int first = player.isSecondaryUseActive() ? 0 : 2;
        for (int i = first; i < 4; i++) {
            if (getItem(i).isEmpty()) continue;
            var harvested = removeItem(i, getItem(i).getCount());
            player.getInventory().placeItemBackInInventory(harvested, Prediction.SERVER_ONLY);
            return;
        }
        player.sendOverlayMessage(Component.translatable("hint.regional_memes." + BuiltInRegistries.BLOCK.getKey(getBlockState().getBlock()).getPath()));
    }

    @Override public ItemStack removeItem(int slot, int amount) {
        var result = inventory.removeItem(slot, amount);
        if (slot == 2 && !result.isEmpty() && kind() == Kind.HUTCH && level instanceof ServerLevel server)
            server.playSound(null, worldPosition, SoundEvents.BAT_AMBIENT, SoundSource.BLOCKS, 0.4F, 1.6F);
        return result;
    }

    @Override public void onLoad() {
        super.onLoad();
        if (level instanceof ServerLevel server) schedule(server);
    }

    private void schedule(ServerLevel server) { server.scheduleTick(worldPosition, getBlockState().getBlock(), INTERVAL); }

    private boolean livingTree(ServerLevel server) {
        if (!server.getBlockState(worldPosition.below()).is(BlockTags.DIRT)) return false;
        for (Direction side : Direction.Plane.HORIZONTAL) {
            var trunk = worldPosition.relative(side);
            if (!server.getBlockState(trunk).is(Blocks.OAK_LOG)) continue;
            for (int height = 1; height <= 9; height++) {
                var crown = trunk.above(height);
                var stem = server.getBlockState(crown);
                if (stem.is(Blocks.OAK_LEAVES) && !stem.getValue(LeavesBlock.PERSISTENT)) return true;
                if (!stem.is(Blocks.OAK_LOG)) break;
                for (Direction branch : Direction.Plane.HORIZONTAL) {
                    var leaf = server.getBlockState(crown.relative(branch));
                    if (leaf.is(Blocks.OAK_LEAVES) && !leaf.getValue(LeavesBlock.PERSISTENT)) return true;
                }
            }
        }
        return false;
    }

    private boolean sea(ServerLevel server) {
        return server.getBiome(worldPosition).is(BiomeTags.IS_OCEAN);
    }

    private boolean viable(ServerLevel server) {
        boolean wet = getBlockState().getValue(BlockStateProperties.WATERLOGGED);
        return switch (kind()) {
            case HUTCH -> !wet && getItem(0).getCount() >= 2 && !getItem(1).isEmpty();
            case ROOTS -> !wet && !getItem(0).isEmpty() && livingTree(server);
            case TRAP -> wet && sea(server) && BlockPos.betweenClosedStream(worldPosition.offset(-1, -1, -1), worldPosition.offset(1, 0, 1))
                    .allMatch(p -> server.getFluidState(p).is(Fluids.WATER) && server.getFluidState(p).isSource());
            case PAN -> !wet && sea(server) && server.canSeeSky(worldPosition.above()) && server.isBrightOutside() && !server.isRainingAt(worldPosition.above())
                    && Direction.Plane.HORIZONTAL.stream().anyMatch(d -> {
                        var water = server.getFluidState(worldPosition.relative(d));
                        return water.is(Fluids.WATER) && water.isSource();
                    });
        };
    }

    private boolean room(int slot, Item item, int amount) {
        var current = getItem(slot);
        return current.isEmpty() || current.is(item) && current.getCount() + amount <= current.getMaxStackSize();
    }

    private void add(int slot, Item item, int amount) {
        setItem(slot, new ItemStack(item, getItem(slot).getCount() + amount));
    }

    void advance(ServerLevel server) {
        schedule(server);
        var type = kind();
        Item result = switch (type) {
            case HUTCH -> modItem("rat");
            case ROOTS -> modItem("cicada_nymph");
            case TRAP -> Items.COD;
            case PAN -> modItem("salt");
        };
        int amount = type == Kind.ROOTS || type == Kind.PAN ? 2 : 1;
        if (!room(2, result, amount) || !viable(server)) return;
        elapsed += INTERVAL;
        server.blockEntityChanged(worldPosition);
        int duration = switch (type) { case HUTCH -> 1200; case ROOTS -> 2400; case TRAP -> 800; case PAN -> 600; };
        if (elapsed < duration) return;
        if (type == Kind.HUTCH) removeItem(1, 1);
        if (type == Kind.ROOTS && room(3, modItem("cicada_egg_twig"), 1)) add(3, modItem("cicada_egg_twig"), 1);
        add(2, result, amount);
        elapsed = 0;
        setChanged();
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        ContainerHelper.saveAllItems(output, inventory.getItems());
        output.putInt("Elapsed", elapsed);
    }
    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        inventory.clearContent();
        ContainerHelper.loadAllItems(input, inventory.getItems());
        elapsed = input.getIntOr("Elapsed", 0);
    }
}
