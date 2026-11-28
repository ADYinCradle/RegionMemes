package dev.beatjapgun.armory;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomModelData;

public record GunLoadout(int rounds, List<WorkshopModule> modules) {
    public static final GunLoadout EMPTY = new GunLoadout(0, List.of());
    public static final Codec<GunLoadout> CODEC = RecordCodecBuilder.<GunLoadout>create(instance -> instance.group(
            Codec.intRange(0, 64).fieldOf("rounds").forGetter(GunLoadout::rounds),
            WorkshopModule.CODEC.listOf(0, 5).fieldOf("modules").forGetter(GunLoadout::modules)
    ).apply(instance, GunLoadout::new)).validate(state ->
            state.modules.stream().map(m -> m.socket).distinct().count() == state.modules.size() ?
                    DataResult.success(state) : DataResult.error(() -> "Duplicate workshop socket"));

    public GunLoadout { modules = List.copyOf(modules); }
    public static GunLoadout of(ItemStack stack) { return stack.getOrDefault(Armory.LOADOUT.get(), EMPTY); }
    public int capacity(WeaponBody body) {
        return body.capacity + (modules.contains(WorkshopModule.EXTENDED_MAGAZINE) ? Math.max(4, body.capacity / 2) : 0);
    }
    public WorkshopModule installed(WorkshopModule.Socket socket) {
        for (var module : modules) if (module.socket == socket) return module;
        return null;
    }
    public void setRounds(ItemStack stack, int amount) {
        stack.set(Armory.LOADOUT.get(), new GunLoadout(amount, modules));
    }
    public GunLoadout changeModule(ItemStack stack, WeaponBody body, WorkshopModule.Socket socket, WorkshopModule next) {
        var changed = new ArrayList<>(modules);
        changed.removeIf(module -> module.socket == socket);
        if (next != null) changed.add(next);
        var state = new GunLoadout(rounds, changed);
        int retained = Math.min(rounds, state.capacity(body));
        var result = new GunLoadout(retained, changed);
        stack.set(Armory.LOADOUT.get(), result);
        stack.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(List.of(),
                List.of(changed.contains(WorkshopModule.SCOPE), changed.contains(WorkshopModule.EXTENDED_MAGAZINE)),
                List.of(), List.of()));
        return result;
    }
}
