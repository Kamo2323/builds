"""Thin helpers over slangpy: device, buffers, kernels and acceleration structures."""
import os
import numpy as np
import slangpy as spy

SHADERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shaders")


class GPU:
    def __init__(self):
        self.dev = spy.Device(type=spy.DeviceType.vulkan, compiler_options={"include_paths": [SHADERS]})
        self._kernels = {}

    def kernel(self, file, entry="main"):
        key = (file, entry)
        if key not in self._kernels:
            self._kernels[key] = self.dev.create_compute_kernel(self.dev.load_program(file, [entry]))
        return self._kernels[key]

    def run(self, file, entry, threads, vars):
        self.kernel(file, entry).dispatch(thread_count=threads, vars=vars)

    def buffer(self, data=None, size=None, stride=4):
        usage = (spy.BufferUsage.shader_resource | spy.BufferUsage.unordered_access
                 | spy.BufferUsage.acceleration_structure_build_input
                 | spy.BufferUsage.copy_source | spy.BufferUsage.copy_destination)
        if data is not None:
            data = np.ascontiguousarray(data)
            return self.dev.create_buffer(size=data.nbytes, struct_size=stride, usage=usage, data=data)
        return self.dev.create_buffer(size=size, struct_size=stride, usage=usage)

    def _build(self, desc, kind):
        sizes = self.dev.get_acceleration_structure_sizes(desc)
        scratch = self.dev.create_buffer(size=sizes.scratch_size, usage=spy.BufferUsage.unordered_access)
        accel = self.dev.create_acceleration_structure(kind=kind, size=sizes.acceleration_structure_size)
        enc = self.dev.create_command_encoder()
        enc.build_acceleration_structure(desc=desc, dst=accel, src=None, scratch_buffer=scratch)
        self.dev.submit_command_buffer(enc.finish())
        return accel

    def blas(self, vbuf, vcount, ibuf, icount, voffset=0, ioffset=0):
        tri = spy.AccelerationStructureBuildInputTriangles({
            "vertex_buffers": [spy.BufferOffsetPair(vbuf, voffset * 12)],
            "vertex_format": spy.Format.rgb32_float,
            "vertex_count": vcount,
            "vertex_stride": 12,
            "index_buffer": spy.BufferOffsetPair(ibuf, ioffset * 4),
            "index_format": spy.IndexFormat.uint32,
            "index_count": icount,
            "flags": spy.AccelerationStructureGeometryFlags.opaque,
        })
        return self._build(spy.AccelerationStructureBuildDesc({"inputs": [tri]}),
                           spy.AccelerationStructureKind.bottom_level)

    def tlas(self, instances):
        """instances: list of (blas, 3x4 numpy transform); instance id = list index."""
        lst = self.dev.create_acceleration_structure_instance_list(len(instances))
        for i, (blas, m) in enumerate(instances):
            lst.write(i, {
                "transform": spy.float3x4([float(v) for v in np.asarray(m).reshape(12)]),
                "instance_id": i,
                "instance_mask": 0xFF,
                "instance_contribution_to_hit_group_index": 0,
                "flags": spy.AccelerationStructureInstanceFlags.none,
                "acceleration_structure": blas.handle,
            })
        return self._build(spy.AccelerationStructureBuildDesc({"inputs": [lst.build_input_instances()]}),
                           spy.AccelerationStructureKind.top_level)


def f3(v):
    return spy.float3(float(v[0]), float(v[1]), float(v[2]))
