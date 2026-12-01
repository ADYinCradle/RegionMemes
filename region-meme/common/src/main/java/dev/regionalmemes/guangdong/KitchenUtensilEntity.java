package dev.regionalmemes.guangdong;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.Containers;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class KitchenUtensilEntity extends BlockEntity implements MenuProvider {
    final SimpleContainer items = new SimpleContainer(CookingMenu.UTENSIL_SLOTS) {
        @Override
        public void setChanged() { KitchenUtensilEntity.this.setChanged(); }
    };
    private final RecipeManager.CachedCheck<CookingRecipe.Input, CookingRecipe> recipes =
            RecipeManager.createCheck(GuangdongCooking.COOKING.get());
    private long readyAt;
    private int duration;
    private ItemStack pending = ItemStack.EMPTY;

    public KitchenUtensilEntity(BlockPos pos, BlockState state) {
        super(GuangdongCooking.UTENSIL.get(), pos, state);
    }

    CookingRecipe.Technique method() {
        return ((KitchenUtensilBlock) getBlockState().getBlock()).method;
    }

    boolean busy() { return !pending.isEmpty(); }
    int duration() { return duration; }
    int remaining() { return busy() ? (int) Math.clamp(readyAt - level.getGameTime(), 0L, duration) : 0; }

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
    private ItemStack returnedContainers() {
        var returns = items.getItem(CookingMenu.RETURN_SLOT);
        for (int slot = 0; slot < CookingMenu.RESULT_SLOT; slot++) {
            var template = items.getItem(slot).getCraftingRemainder();
            if (template != null) {
                var addition = template.create();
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
                && returnedContainers() != null ? recipe : null;
    }

    boolean canStart(ServerLevel server) { return matching(server, input()) != null; }

    boolean start(ServerLevel server, Player player) {
        var input = input();
        var recipe = matching(server, input);
        if (recipe == null) return false;
        pending = recipe.value().assemble(input);
        duration = recipe.value().duration();
        readyAt = server.getGameTime() + duration;
        setChanged();
        server.scheduleTick(worldPosition, getBlockState().getBlock(), duration);
        player.triggerRecipeCrafted(recipe, java.util.List.of(input.ingredient(), input.seasoning()));
        return true;
    }

    void finishWhenReady(ServerLevel server) {
        if (!busy()) return;
        int remaining = remaining();
        if (remaining > 0) {
            server.scheduleTick(worldPosition, getBlockState().getBlock(), remaining);
            return;
        }
        var returns = returnedContainers();
        var output = items.getItem(CookingMenu.RESULT_SLOT);
        if (returns == null || !fits(output, pending)) {
            server.scheduleTick(worldPosition, getBlockState().getBlock(), 20);
            return;
        }
        items.removeItem(0, 1);
        items.removeItem(1, 1);
        items.setItem(CookingMenu.RESULT_SLOT, combined(output, pending));
        items.setItem(CookingMenu.RETURN_SLOT, returns);
        pending = ItemStack.EMPTY;
        readyAt = 0;
        duration = 0;
        setChanged();
        var sound = method() == CookingRecipe.Technique.MIX ? SoundEvents.BOTTLE_EMPTY : SoundEvents.WOOD_PLACE;
        server.playSound(null, worldPosition, sound, SoundSource.BLOCKS, 0.55F, 1.15F);
    }

    @Override
    public Component getDisplayName() { return getBlockState().getBlock().getName(); }

    @Override
    public CookingMenu createMenu(int id, Inventory inventory, Player player) {
        return CookingMenu.openAt(id, inventory, this, this);
    }

    @Override
    public void writeClientSideData(ServerPlayer player, AbstractContainerMenu menu, RegistryFriendlyByteBuf buffer) {
        ((CookingMenu) menu).writeTabs(buffer);
    }

    @Override
    protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        ContainerHelper.saveAllItems(output, items.getItems());
        if (busy()) {
            output.store("Pending", ItemStack.CODEC, pending);
            output.putLong("ReadyAt", readyAt);
            output.putInt("Duration", duration);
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
    }

    @Override
    public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        super.preRemoveSideEffects(pos, state);
        if (level instanceof ServerLevel server) Containers.dropContents(server, pos, items);
    }
}
