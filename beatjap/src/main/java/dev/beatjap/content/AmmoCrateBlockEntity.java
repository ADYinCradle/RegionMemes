package dev.beatjap.content;

import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.NonNullList;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import org.jspecify.annotations.Nullable;

public final class AmmoCrateBlockEntity extends BaseContainerBlockEntity {
    private NonNullList<ItemStack> items = NonNullList.withSize(27, ItemStack.EMPTY);
    private @Nullable UUID owner;

    public AmmoCrateBlockEntity(BlockPos pos, BlockState state) {
        super(BeatjapContent.AMMO_CRATE_ENTITY.get(), pos, state);
    }

    public @Nullable UUID getOwnerId() {
        return owner;
    }

    void setOwner(UUID owner) {
        this.owner = owner;
        setChanged();
    }

    static void registerSupply(RegisterCapabilitiesEvent event) {
        var supply = BlockCapability.create(Identifier.parse("beatjap:crew_supply"), Container.class, Player.class);
        event.registerBlockEntity(supply, BeatjapContent.AMMO_CRATE_ENTITY.get(), AmmoCrateBlockEntity::supplyFor);
    }

    private @Nullable Container supplyFor(Player requester) {
        var id = getOwnerId();
        if (id == null || !(level instanceof ServerLevel world)) return null;
        if (id.equals(requester.getUUID())) return this;
        var team = requester.getTeam();
        if (team == null) return null;
        var server = world.getServer();
        var placer = server.getPlayerList().getPlayer(id);
        var ownerTeam = placer != null ? placer.getTeam() : server.services().nameToIdCache().get(id)
                .map(profile -> server.getScoreboard().getPlayersTeam(profile.name())).orElse(null);
        return team == ownerTeam ? this : null;
    }

    @Override
    public int getContainerSize() {
        return items.size();
    }

    @Override
    protected NonNullList<ItemStack> getItems() {
        return items;
    }

    @Override
    protected void setItems(NonNullList<ItemStack> items) {
        this.items = items;
    }

    @Override
    protected Component getDefaultName() {
        return getBlockState().getBlock().getName();
    }

    @Override
    protected ChestMenu createMenu(int id, Inventory inventory) {
        return ChestMenu.threeRows(id, inventory, this);
    }

    @Override
    protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        items.clear();
        ContainerHelper.loadAllItems(input, items);
        owner = input.read("owner", UUIDUtil.CODEC).orElse(null);
    }

    @Override
    protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        ContainerHelper.saveAllItems(output, items);
        output.storeNullable("owner", UUIDUtil.CODEC, owner);
    }
}
