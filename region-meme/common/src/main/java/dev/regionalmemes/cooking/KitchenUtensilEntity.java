package dev.regionalmemes.cooking;

import dev.regionalmemes.cooking.CookingRecipe.Technique;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.TagKey;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CampfireBlock;
import net.minecraft.world.level.block.LayeredCauldronBlock;
import org.jspecify.annotations.Nullable;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public class KitchenUtensilEntity extends BlockEntity implements MenuProvider, SidedFoodContainer {
    final SimpleContainer items = new SimpleContainer(CookingMenu.UTENSIL_SLOTS) {
        @Override
        public void setChanged() { KitchenUtensilEntity.this.changed(); }
    };
    private final RecipeManager.CachedCheck<CookingRecipe.Input, CookingRecipe> recipes =
            RecipeManager.createCheck(Kitchen.COOKING.get());
    private static final TagKey<Block> HEAT = TagKey.create(Registries.BLOCK, Kitchen.id("kitchen_heat_sources"));
    private int primaryCount = 1;
    private boolean packInSeasoning, powered;
    private Technique active;
    private int hotTicks;
    private long readyAt;
    private int duration;
    private ItemStack pending = ItemStack.EMPTY;

    public KitchenUtensilEntity(BlockPos pos, BlockState state) {
        this(Kitchen.UTENSIL.get(), pos, state);
    }

    protected KitchenUtensilEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    @Override public SimpleContainer storage() { return items; }

    @Override
    public boolean canPlaceItem(int slot, ItemStack stack) {
        if (busy() || level == null || slot < 0 || slot > 1) return false;
        var station = method();
        return level.recipeAccess().propertySet(slot == 0 ? station.ingredients : station.seasonings).test(stack)
                || (slot == 1 && station == Technique.PLATE && stack.has(DataComponents.FOOD));
    }

    void powerChanged(ServerLevel server) {
        boolean signal = server.hasNeighborSignal(worldPosition);
        if (signal == powered) return;
        powered = signal;
        setChanged();
        if (signal) start(server, null);
    }

    public boolean outputReady() {
        return !items.getItem(CookingMenu.RESULT_SLOT).isEmpty() || !items.getItem(CookingMenu.RETURN_SLOT).isEmpty();
    }

    protected ItemStack stored(int index) { return items.getItem(index); }
    protected ItemStack batchResult() { return pending; }
    protected void updateAppearance(ServerLevel server) { }

    private void changed() {
        setChanged();
        if (level instanceof ServerLevel server && !isRemoved() && server.getBlockEntity(worldPosition) == this) {
            updateAppearance(server);
        }
    }

    private boolean heated() {
        var pos = worldPosition.below();
        // A single countertop supports a pot or wok above a real heat source.
        if (level.getBlockState(pos).is(Kitchen.COUNTER.get())) pos = pos.below();
        var below = level.getBlockState(pos);
        return below.is(HEAT) && below.getValueOrElse(BlockStateProperties.LIT, true);
    }

    @Nullable
    private BlockPos waterBath() {
        for (Direction side : Direction.Plane.HORIZONTAL) {
            var next = worldPosition.relative(side);
            if (level.hasChunkAt(next) && level.getBlockState(next).is(Blocks.WATER_CAULDRON)) return next;
        }
        var base = worldPosition.below();
        if (level.getBlockState(base).is(Kitchen.COUNTER.get())) {
            if (level.getBlockState(base.below()).is(Blocks.WATER_CAULDRON)) return base.below();
            for (Direction side : Direction.Plane.HORIZONTAL) {
                var next = base.relative(side);
                if (level.hasChunkAt(next) && level.getBlockState(next).is(Blocks.WATER_CAULDRON)) return next;
            }
        }
        return null;
    }

    int missingCondition(Technique technique) {
        if (technique == Technique.ACETIFY) return level.getBlockState(worldPosition.above()).isAir() ? 0 : 4;
        if (technique == Technique.SMOKE) return CampfireBlock.isSmokeyPos(level, worldPosition) ? 0 : 2;
        if (technique.timedByEnvironment()) return heated() ? 0 : 1;
        return technique.usesBath() && !busy() && waterBath() == null ? 3 : 0;
    }
    Technique activeMethod() { return active == null ? method() : active; }

    @Override
    public void onLoad() {
        super.onLoad();
        if (busy() && level instanceof ServerLevel server) schedule(server);
    }

    private void schedule(ServerLevel server) {
        int delay = activeMethod().timedByEnvironment() ? 1 : Math.max(1, remaining());
        server.scheduleTick(worldPosition, getBlockState().getBlock(), delay);
    }

    CookingRecipe.Technique method() {
        return ((KitchenUtensilBlock) getBlockState().getBlock()).method;
    }

    boolean busy() { return !pending.isEmpty(); }
    int duration() { return duration; }
    int remaining() { return activeMethod().timedByEnvironment() ? hotTicks : busy() ? (int) Math.clamp(readyAt - level.getGameTime(), 0L, duration) : 0; }

    private CookingRecipe.Input input() {
        return new CookingRecipe.Input(method(), items.getItem(0), items.getItem(1));
    }

    private static boolean fits(ItemStack current, ItemStack addition) {
        return addition.isEmpty() || ((current.isEmpty() || ItemStack.isSameItemSameComponents(current, addition))
                && current.getCount() + addition.getCount() <= addition.getMaxStackSize());
    }

    private static ItemStack combined(ItemStack current, ItemStack addition) {
        return addition.isEmpty() ? current : addition.copyWithCount(current.getCount() + addition.getCount());
    }

    // Keep container remainders at the utensil even if the cook leaves before it finishes.
    private ItemStack returnedContainers(int count, boolean keepSecondary) {
        var returns = items.getItem(CookingMenu.RETURN_SLOT);
        for (int slot = 0; slot < CookingMenu.RESULT_SLOT; slot++) {
            if (slot == 1 && keepSecondary) continue; // The filling and its container are inside the dish.
            var template = items.getItem(slot).getCraftingRemainder();
            if (template != null) {
                var addition = template.create();
                if (slot == 0) addition.setCount(addition.getCount() * count);
                if (!fits(returns, addition)) return null;
                returns = combined(returns, addition);
            }
        }
        return returns;
    }

    private RecipeHolder<CookingRecipe> matching(ServerLevel server, CookingRecipe.Input input) {
        if (busy() || input.ingredient().isEmpty()) return null;
        var recipe = recipes.getRecipeFor(input, server).orElse(null);
        if (recipe == null) return null;
        var result = recipe.value().assemble(input);
        return result.getItem().isEnabled(server.enabledFeatures()) && fits(items.getItem(CookingMenu.RESULT_SLOT), result)
                && returnedContainers(recipe.value().primaryUsed(input), recipe.value().packInSeasoning() || recipe.value().technique() == Technique.WRAP) != null ? recipe : null;
    }

    RecipeHolder<CookingRecipe> preview(ServerLevel server) { return matching(server, input()); }

    boolean startFromHand(ServerLevel server, Player player, ItemStack held) {
        if (busy() || !items.getItem(0).isEmpty() || !items.getItem(1).isEmpty()) return false;
        var recipe = matching(server, new CookingRecipe.Input(method(), held, ItemStack.EMPTY));
        if (recipe == null) return false;
        int amount = recipe.value().count();
        items.setItem(0, held.copyWithCount(amount));
        if (!start(server, player)) {
            items.setItem(0, ItemStack.EMPTY);
            return false;
        }
        held.consume(amount, player);
        return true;
    }

    boolean start(ServerLevel server, @Nullable Player player) {
        var input = input();
        var recipe = matching(server, input);
        if (recipe == null || missingCondition(recipe.value().technique()) != 0) return false;
        primaryCount = recipe.value().primaryUsed(input);
        packInSeasoning = recipe.value().packInSeasoning() || recipe.value().technique() == Technique.WRAP;
        active = recipe.value().technique();
        pending = recipe.value().assemble(input);
        duration = recipe.value().duration();
        readyAt = server.getGameTime() + duration;
        hotTicks = active.timedByEnvironment() ? duration : 0;
        if (active.usesBath()) {
            var bath = waterBath();
            LayeredCauldronBlock.lowerFillLevel(server.getBlockState(bath), server, bath);
        }
        changed();
        schedule(server);
        if (player != null) player.triggerRecipeCrafted(recipe, java.util.List.of(input.ingredient(), input.seasoning()));
        return true;
    }

    void finishWhenReady(ServerLevel server) {
        if (!busy()) return;
        if (activeMethod().timedByEnvironment() && hotTicks > 0) {
            if (missingCondition(activeMethod()) == 0) {
                hotTicks--;
                server.blockEntityChanged(worldPosition);
            }
            if (hotTicks > 0) {
                schedule(server);
                return;
            }
        }
        int remaining = remaining();
        if (remaining > 0) {
            server.scheduleTick(worldPosition, getBlockState().getBlock(), remaining);
            return;
        }
        var returns = returnedContainers(primaryCount, packInSeasoning || activeMethod() == Technique.WRAP);
        var output = items.getItem(CookingMenu.RESULT_SLOT);
        if (returns == null || !fits(output, pending)) {
            server.scheduleTick(worldPosition, getBlockState().getBlock(), 20);
            return;
        }
        var sound = switch (activeMethod()) {
            case MIX -> SoundEvents.BOTTLE_EMPTY;
            case GRIND -> SoundEvents.GRINDSTONE_USE;
            case FRY -> SoundEvents.FURNACE_FIRE_CRACKLE;
            case FERMENT, ACETIFY -> SoundEvents.BARREL_CLOSE;
            case PLATE -> pending.is(dev.regionalmemes.RegionalMemes.SAN_ZHI.get()) ? SoundEvents.BAT_AMBIENT : SoundEvents.WOOD_PLACE;
            case WASH, SOAK, BOIL, BRAISE -> SoundEvents.BUCKET_EMPTY;
            case SMOKE -> SoundEvents.FURNACE_FIRE_CRACKLE;
            case PRESS, KNEAD, ROLL, SHAPE, WRAP, DRY, CURE -> SoundEvents.WOOD_PLACE;
        };
        items.removeItem(0, primaryCount);
        items.removeItem(1, 1);
        items.setItem(CookingMenu.RESULT_SLOT, combined(output, pending));
        items.setItem(CookingMenu.RETURN_SLOT, returns);
        pending = ItemStack.EMPTY;
        readyAt = 0;
        duration = 0;
        primaryCount = 1;
        active = null;
        changed();
        server.playSound(null, worldPosition, sound, SoundSource.BLOCKS, 0.55F, 1.15F);
    }

    @Override
    public Component getDisplayName() { return getBlockState().getBlock().getName(); }

    @Override
    public CookingMenu createMenu(int id, Inventory inventory, Player player) {
        return CookingMenu.openAt(id, inventory, this);
    }

    @Override
    public void writeClientSideData(ServerPlayer player, AbstractContainerMenu menu, RegistryFriendlyByteBuf buffer) {
        ((CookingMenu) menu).writeTabs(buffer);
    }

    @Override
    protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        ContainerHelper.saveAllItems(output, items.getItems());
        output.putBoolean("Powered", powered);
        if (busy()) {
            output.store("Pending", ItemStack.CODEC, pending);
            output.putLong("ReadyAt", readyAt);
            output.putInt("Duration", duration);
            output.putInt("PrimaryCount", primaryCount);
            output.putBoolean("PackInSeasoning", packInSeasoning);
            output.putInt("HotTicks", hotTicks);
            output.putString("Method", activeMethod().getSerializedName());
        }
    }

    @Override
    protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        items.clearContent();
        ContainerHelper.loadAllItems(input, items.getItems());
        pending = input.read("Pending", ItemStack.CODEC).orElse(ItemStack.EMPTY);
        readyAt = input.getLongOr("ReadyAt", 0);
        duration = input.getIntOr("Duration", 0);
        primaryCount = input.getIntOr("PrimaryCount", 1);
        hotTicks = input.getIntOr("HotTicks", 0);
        powered = input.getBooleanOr("Powered", false);
        packInSeasoning = input.getBooleanOr("PackInSeasoning", false);
        active = method();
        String saved = input.getStringOr("Method", "");
        for (var t : Technique.values()) if (t.getSerializedName().equals(saved)) active = t;
    }

    /** Older racks/barrels stored a single physical stack and an absolute completion time. */
    protected void loadLegacy(ItemStack ingredient, ItemStack result, long end, int ticks, boolean finished) {
        if (finished) {
            items.setItem(CookingMenu.RESULT_SLOT, result);
        } else {
            items.setItem(0, ingredient);
            pending = result;
            duration = ticks;
            readyAt = end;
            active = method();
        }
    }

}
