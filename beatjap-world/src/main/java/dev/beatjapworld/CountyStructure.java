package dev.beatjapworld;

import com.mojang.serialization.MapCodec;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.structures.JigsawStructure;

final class CountyStructure extends Structure {
    private static final MapCodec<CountyStructure> CODEC = JigsawStructure.CODEC.xmap(CountyStructure::new, c -> c.town);
    static final StructureType<CountyStructure> TYPE = () -> CODEC;
    private final JigsawStructure town;

    private CountyStructure(JigsawStructure town) {
        super(town.getModifiedStructureSettings());
        this.town = town;
    }

    @Override
    public StructureType<?> type() {
        return TYPE;
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
        return town.findGenerationPoint(context).map(stub -> new GenerationStub(stub.position(), builder -> {
            var pieces = stub.getPiecesBuilder().build().pieces();
            pieces.forEach(builder::addPiece);
            var walls = pieces.getFirst().getBoundingBox();
            var nw = new BlockPos(walls.minX(), walls.minY(), walls.minZ());
            // World directions after the parent has rotated. Each origin is approach (0,0,0).
            var gates = List.of(new Gate(nw.offset(41, 0, 96), Rotation.NONE),
                    new Gate(nw.offset(-1, 0, 41), Rotation.CLOCKWISE_90),
                    new Gate(nw.offset(54, 0, -1), Rotation.CLOCKWISE_180),
                    new Gate(nw.offset(96, 0, 54), Rotation.COUNTERCLOCKWISE_90));
            var candidate = gates.getFirst();
            int best = Integer.MAX_VALUE;
            for (var gate : gates) {
                int score = gate.score(context);
                if (score < best) {
                    candidate = gate;
                    best = score;
                }
                if (best == 0) break;
            }
            for (var gate : gates) builder.addPiece(new CountyExit(gate.origin, gate.rotation, gate == candidate));
        }));
    }

    private record Gate(BlockPos origin, Rotation rotation) {
        // Base noise only ranks candidates. Check the actual terrain after beard_box and carving.
        int score(GenerationContext context) {
            return difference(context, 6, 13) + difference(context, 1, 10) + difference(context, 12, 10);
        }

        int difference(GenerationContext context, int x, int z) {
            var p = origin.offset(new BlockPos(x, 0, z).rotate(rotation));
            int height = context.chunkGenerator().getFirstOccupiedHeight(p.getX(), p.getZ(),
                    Heightmap.Types.WORLD_SURFACE_WG, context.heightAccessor(), context.randomState());
            return Math.abs(height - p.getY());
        }
    }
}
