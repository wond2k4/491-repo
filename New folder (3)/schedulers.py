#!/usr/bin/env python3
# RAN scheduler in Python
# Code for students that implements simulated RAN over time.  Students need to code missing parts of main routine, as well as
# scheduling functions RR(), BET(), MT(), PF()
# Last update: Apr 19, 2024 - Nikko

# required numpy library
import csv
import numpy as np
import os

# Constants
CQI_MAX = 15
BETA = 0.125
tmax = 1000
N_UE = 10
N_RB = 12
PF_R_i = np.ones(N_UE, dtype=float)
BET_R_i = np.ones(N_UE, dtype=float)
MAX_LINE_LENGTH = 100
NUM_VALUES = 11
# average throughput values for BET and PFex
BET_R_i = np.ones(N_UE, dtype=float)
PF_R_i = np.ones(N_UE, dtype=float)

# Global arrays
# CQI = np.zeros((tmax + 1, N_UE), dtype=int)
# arriving_bits = np.zeros((tmax + 1, N_UE), dtype=int)
BITS_PER_SYMBOL_by_CQI_value = np.array([0, 2, 2, 2, 2, 4, 4, 4, 4, 6, 6, 6, 6, 8, 8, 8])
# queue_length_in_bits = np.array([500] * N_UE)
# sum_queue_length_in_bits = np.zeros(N_UE, dtype=int)
# sum_nbits_sent_so_far = np.zeros(N_UE, dtype=int)


# INIT FUNCTION - load files
def init_load_files(CQI_FILENAME="PA1_CQI.dat", nbit_FILENAME="PA1_arriving_bits.dat"):
    CQI = np.zeros((tmax + 1, N_UE), dtype=int)
    arriving_bits = np.zeros((tmax + 1, N_UE), dtype=int)
    try:
        # Open and read in CQI values
        with open(CQI_FILENAME) as file:
            reader = csv.reader(file)
            for row in reader:
                tval = int(row[0])
                CQI[tval] = row[1:]

        # Open and read in number of bit arrivals per time unit per UE values
        with open(nbit_FILENAME) as file:
            reader = csv.reader(file)
            for row in reader:
                tval = int(row[0])
                arriving_bits[tval] = row[1:]

    except FileNotFoundError as e:
        print(f"Unable to open file: {e}")
        exit()

    except Exception as e:
        print(f"Error reading or processing the files: {e}")
        exit()

    return (CQI, arriving_bits)

def write_csv_results(history_bits_sent, history_rbs_sent, scheduler_name="RR"):
    try:
        out_dir = "graphing"
        if not os.path.exists(out_dir):
            os.makedirs(out_dir)
            
        filename1 = os.path.join(out_dir, f"{scheduler_name}_bits_sent.csv")
        filename2 = os.path.join(out_dir, f"{scheduler_name}_rbs_sent.csv")
        
        with open(filename1, 'w', newline='') as f1:
            writer1 = csv.writer(f1)
            writer1.writerow(['time', 'ue_id', 'number_of_bits_sent'])
            for t in range(1, tmax + 1):
                for ue in range(N_UE):
                    writer1.writerow([t, ue, history_bits_sent[t][ue]])
                    
        with open(filename2, 'w', newline='') as f2:
            writer2 = csv.writer(f2)
            writer2.writerow(['time', 'ue_id', 'number_of_ues_sent'])
            for t in range(1, tmax + 1):
                for ue in range(N_UE):
                    writer2.writerow([t, ue, history_rbs_sent[t][ue]])
    except Exception as e:
        print(f"Error writing CSV files: {e}")

def print_info_before(t, CQI_t, arriving_bits_t, queue_length_in_bits, sum_nbits_sent_so_far):
    print("\nScheduler info at time: " + str(t) + " BEFORE scheduling")
    print("   CQI for each UE queue:           " + " ".join(f"{x:06d}" for x in CQI_t) + " ")
    print("   bits/symbol per UE, for UE CQI:  " + " ".join(f"{BITS_PER_SYMBOL_by_CQI_value[x]:06d}" for x in CQI_t) + " ")
    print("   nbits arriving, per UE queue:    " + " ".join(f"{x:06d}" for x in arriving_bits_t) + " ")
    print("   #bits in UE q (after arrivals):  " + " ".join(f"{x:06d}" for x in queue_length_in_bits) + " ")
    print("   nbits sent so far, per UE queue: " + " ".join(f"{x:06d}" for x in sum_nbits_sent_so_far) + " ")

def print_info_after(UE_to_RB_count, UE_to_RB_nbits, queue_length_in_bits, sum_nbits_sent_so_far):
    print("  AFTER scheduling:")
    print("   # RB's assigned to each UE:      " + " ".join(f"{x:06d}" for x in UE_to_RB_count) + " ")
    print("   #bits sent by each UE this time: " + " ".join(f"{x:06d}" for x in UE_to_RB_nbits) + " ")
    print("   #bits in UE q (after send):      " + " ".join(f"{x:06d}" for x in queue_length_in_bits) + " ")
    print("   nbits sent so far, per UE queue: " + " ".join(f"{x:06d}" for x in sum_nbits_sent_so_far) + " ")


def main():
    # Initialize the simulation 

    # load files
    CQI, arriving_bits = init_load_files()

    # current CQI value for UE[0] through UE[9]
    current_CQI = [0] * N_UE
    # current # bits arriving for eventual transmission for UE[0] through UE[9]
    current_nbits_arriving = [0] * N_UE
    # current bits in the queues
    queue_length_in_bits = np.array([500] * N_UE)
    # total bits sent 
    sum_nbits_sent_so_far = np.zeros(N_UE, dtype=int)
    # total queue length
    sum_queue_length_in_bits = np.zeros(N_UE, dtype=int)
    # performance stats averaged over all tmx time steps
    avg_queue_length_in_bits = [0] * N_UE
    avg_throughput = [0] * N_UE

    # initialize history arrays for CSV
    history_bits_sent = np.zeros((tmax + 1, N_UE), dtype=int)
    history_rbs_sent = np.zeros((tmax + 1, N_UE), dtype=int)
    # track running sum of RBs assigned just like sum_nbits_sent_so_far
    total_rbs_sent_so_far = np.zeros(N_UE, dtype=int)
    
    # scheduler name for CSV output (change this to "BET", "MT", or "PF" when implementing them)
    scheduler_name = "RR"

    # Simulation loop for each time step
    for t in range(1, tmax + 1):

        # get CQI values for UE's 0 ... 9 for this time unit into current_QCI[0] ... current_QCI[9]
        for i in range(0, N_UE):
            current_CQI[i] = CQI[t][i]

        # get number of arriving bits for each UE for this time unit E
        for i in range(0, N_UE):
            current_nbits_arriving[i] = arriving_bits[t][i];
    
        # udpate queue length of unsent bits for each UE by adding in number of current arrived bits
        # update sum of queue lengths over all intervals for each UE, so we can compute average queue length per UE later
        # initialize   UE_to_RB_count[] and UE_to_RB_nbits[], which will be completed by scheduler.
        for i in range(N_UE):
            queue_length_in_bits[i] += current_nbits_arriving[i]
            sum_queue_length_in_bits[i] += queue_length_in_bits[i]


        # UE_to_RB_count[i] in # of RBs assigned to UEi, returned by the scheduler
        UE_to_RB_count = [0] * N_UE
        # UE_to_RB_count[i] in # bits from UEi queue to be tranmsitted in RBs this time unit returned by the scheduler
        UE_to_RB_nbits = [0] * N_UE

        # Optional printing of detailed information before processing
        if t <= 6:
            print_info_before(t, CQI[t], arriving_bits[t], queue_length_in_bits, sum_nbits_sent_so_far)

        ########################################################################
        ## Scheduling: Students will implement RR, BET, MT, or PF scheduling. ##
        ########################################################################
        
        # change RR to other scheduling.
        if RR(UE_to_RB_count, UE_to_RB_nbits, queue_length_in_bits, sum_nbits_sent_so_far, current_CQI) == -1:
            print("panic: RR scheduler returned -1")
            break
            
        for i in range(0, N_UE):
            # update variables
            queue_length_in_bits[i] -= UE_to_RB_nbits[i]
            sum_nbits_sent_so_far[i] += UE_to_RB_nbits[i]
            total_rbs_sent_so_far[i] += UE_to_RB_count[i]
            
            # store history for CSV
            history_bits_sent[t][i] = sum_nbits_sent_so_far[i]
            history_rbs_sent[t][i] = total_rbs_sent_so_far[i]
        if t <= 6:
            print_info_after(UE_to_RB_count, UE_to_RB_nbits, queue_length_in_bits, sum_nbits_sent_so_far)

    # Compute average metrics after all time steps
    for i in range(N_UE):
        avg_queue_length_in_bits[i] = sum_queue_length_in_bits[i] // tmax
        avg_throughput[i] = sum_nbits_sent_so_far[i] // tmax

    # Printing final average metrics
    print("\n  Average throughput per UE:       " + ' '.join(f"{x:06d}" for x in avg_throughput) + " ")
    print("  Average UE queue length in bits: " + ' '.join(f"{x:06d}" for x in avg_queue_length_in_bits) + " \n")

    # Write CSV files at the end of simulation
    write_csv_results(history_bits_sent, history_rbs_sent, scheduler_name)

########################################################
## Implement your RR, BET, MT, or PF scheduling here. ##
########################################################

# for RR - UE that is currently first/next in Round Robin sequence to get assigned an RB.  GLOBAL variable
RR_current_UE = 0

# implement round robin scheduling at time t, given queue_length_in_bits[i],CQI[t][i] for UEi
# update global vars to reflect  transmitted bits from queuelength count, increase # bits trasnmitted for each UE under RR
def RR(UE_to_RB_count, UE_to_RB_nbits, queue_length_in_bits, sum_nbits_sent_so_far, current_CQI): 

    global RR_current_UE

    # internal RR use, updated as RBs assigned; main() will update queue_length_in_bits[]
    RR_internal_queue_length_in_bits = np.copy(queue_length_in_bits)       

    # assign i_th RB to a UE
    for i in range(N_RB): 
        nzerobits = 0
        # find next UE with data bits to be sent, starting at RR_current_UE
        # check RR-internal queue length variable to see if there are enough bits to make at least one symbol for RR_current_UE. 
        while RR_internal_queue_length_in_bits[RR_current_UE] < BITS_PER_SYMBOL_by_CQI_value[current_CQI[RR_current_UE]]:
            RR_current_UE = (RR_current_UE + 1) % N_UE
            nzerobits += 1
            # no data to send at all - if all queues empty there's a problem!
            if nzerobits > N_UE:
                return -1

        # get CQI for this UE
        current_UE_CQI = current_CQI[RR_current_UE]
        # get # bits per symbol for this UE, given CQI for this UE
        bits_per_symbol = BITS_PER_SYMBOL_by_CQI_value[current_UE_CQI]
        # current queue length for this UE in symbols
        nsymbols = RR_internal_queue_length_in_bits[RR_current_UE] // bits_per_symbol
        # if more than 84 symbols worth of data in queue, fill entire RB with 84 symbols
        nsymbols_sent = min(nsymbols, 84)  

        # total bits to sent
        nbits_sent = nsymbols_sent * bits_per_symbol

        # increase total bits sent to this UE
        UE_to_RB_nbits[RR_current_UE] += nbits_sent
        # increase total RB counter to this UE
        UE_to_RB_count[RR_current_UE] += 1
        
        # update internal QL
        RR_internal_queue_length_in_bits[RR_current_UE] -= nbits_sent;  

        # move to the next UE
        RR_current_UE = (RR_current_UE + 1) % N_UE

    return 0

# implement blind equal throughput (BET) scheduling at time t, given queue_length_in_bits[i],current_CQI[i] 
# and any other variables or data strcutures you need to adding                                             
def BET(UE_to_RB_count, UE_to_RB_nbits, queue_length_in_bits, sum_nbits_sent_so_far, current_CQI):
    global BET_R_i

    BET_internal_queue_length_in_bits = np.copy(queue_length_in_bits)
    r_i = np.zeros(N_UE, dtype=float)  # keeps track of bits sent during this time step
    visited_UEs = set()  # keeps track of UEs already chosen at this time step
    tot_assigned_RBs = 0

    while tot_assigned_RBs < N_RB:
        min_throughput_UE = -1  # flag to show no valid UE has been found yet
        min_R_value = float('inf')  # start high because we are looking for the smallest R_i value

        for i in range(N_UE):
            if i in visited_UEs:
                continue  # skip UEs already chosen at this time step

            bits_per_symbol = BITS_PER_SYMBOL_by_CQI_value[current_CQI[i]]

            if bits_per_symbol == 0:
                continue  # skip UEs with CQI of 0 since they cannot transmit any bits

            if BET_internal_queue_length_in_bits[i] < bits_per_symbol:
                continue  # skip UEs that do not have enough bits to send at least one symbol

            # choose the UE with the lowest average throughput so far
            if BET_R_i[i] < min_R_value:
                min_R_value = BET_R_i[i]
                min_throughput_UE = i

        if min_throughput_UE == -1:
            return -1  # no UE had any bits to send, so we cannot assign this RB to anyone

        bits_per_symbol = BITS_PER_SYMBOL_by_CQI_value[current_CQI[min_throughput_UE]]

        # give this UE as many RBs as possible
        while tot_assigned_RBs < N_RB:
            if BET_internal_queue_length_in_bits[min_throughput_UE] < bits_per_symbol:
                break  # this UE does not have enough bits to send another symbol

            nsymbols = BET_internal_queue_length_in_bits[min_throughput_UE] // bits_per_symbol
            nsymbols_sent = min(nsymbols, 84)  # limit to 84 symbols per RB
            nbits_sent = nsymbols_sent * bits_per_symbol  # convert symbols to bits

            if nbits_sent == 0:
                break  # this UE cannot send any bits

            UE_to_RB_nbits[min_throughput_UE] += nbits_sent  # update bits sent to this UE
            UE_to_RB_count[min_throughput_UE] += 1  # update RB count for this UE
            r_i[min_throughput_UE] += nbits_sent  # update bits sent during this time step

            BET_internal_queue_length_in_bits[min_throughput_UE] -= nbits_sent  # update internal queue
            tot_assigned_RBs += 1

        visited_UEs.add(min_throughput_UE)  # mark this UE as already chosen for this time step

    # update average throughput for each UE after this time step
    for i in range(N_UE):
        BET_R_i[i] = BETA * BET_R_i[i] + (1 - BETA) * r_i[i]

    return 0

# implement maximum throughput (MT) scheduling at time t, given queue_length_in_bits[i],current_CQI[i] 
# and any other variables or data strcutures you need to adding                                             
def MT(UE_to_RB_count, UE_to_RB_nbits, queue_length_in_bits, sum_nbits_sent_so_far, current_CQI):
    MT_internal_queue_length_in_bits = np.copy(queue_length_in_bits)
    visited_UEs = set() # to keep track of which UEs we've already considered for this RB
    tot_assigned_RBs = 0

    while tot_assigned_RBs < N_RB:
        # none of the values will be -1 so this serves as a flag to indicate if we found any UE with bits to send
        max_throughput_UE = -1
        max_CQI = -1    
        for i in range(N_UE):
            if i in visited_UEs:
                continue # skip UEs we've already chosen for this RB
            ue_CQI = current_CQI[i]
            bits_per_symbol = BITS_PER_SYMBOL_by_CQI_value[current_CQI[i]]
            if bits_per_symbol == 0:
                continue # skip over UEs with CQI of 0 since they can't transmit any bits
            if MT_internal_queue_length_in_bits[i] < bits_per_symbol:
                continue # skip over UEs that don't have enough bits to send at least one symbol
            # check if the current UE has higher throughput than the max found so far
            if ue_CQI > max_CQI:
                max_CQI = ue_CQI
                max_throughput_UE = i

        if max_throughput_UE == -1:
            return -1 # no UE had any bits to send, so we can't assign this RB to anyone
        
        while tot_assigned_RBs < N_RB and max_throughput_UE != -1:
            if MT_internal_queue_length_in_bits[max_throughput_UE] < BITS_PER_SYMBOL_by_CQI_value[current_CQI[max_throughput_UE]]:
                break # this UE doesn't have enough bits to send another symbol, so we need to find the next best UE for the remaining RBs

            bits_per_symbol = BITS_PER_SYMBOL_by_CQI_value[current_CQI[max_throughput_UE]]
            nsymbols = MT_internal_queue_length_in_bits[max_throughput_UE] // bits_per_symbol
            nsymbols_sent = min(nsymbols, 84)
            nbits_sent = nsymbols_sent * bits_per_symbol

            if nbits_sent == 0:
                break # this UE doesn't have enough bits to send any symbols 

            UE_to_RB_nbits[max_throughput_UE] += nbits_sent   # update the total bits sent to this UE
            UE_to_RB_count[max_throughput_UE] += 1  
            tot_assigned_RBs += 1        

            # update internal queue length for this UE
            MT_internal_queue_length_in_bits[max_throughput_UE] -= nbits_sent

        visited_UEs.add(max_throughput_UE) # mark this UE as visited for this RB assignment

    return 0

# implement proportionally fair (PF) scheduling at time t, given queue_length_in_bits[i], current_CQI[i]
# and any other variables or data structures you need to add
def PF(UE_to_RB_count, UE_to_RB_nbits, queue_length_in_bits, sum_nbits_sent_so_far, current_CQI):
    global PF_R_i

    PF_internal_queue_length_in_bits = np.copy(queue_length_in_bits)
    r_i = np.zeros(N_UE, dtype=float)  # keeps track of bits sent during this time step
    visited_UEs = set()  # keeps track of UEs already chosen at this time step
    tot_assigned_RBs = 0

    while tot_assigned_RBs < N_RB:
        best_pf_UE = -1  # flag to show no valid UE has been found yet
        best_pf_metric = -1  # start low because we are looking for the largest PF metric

        for i in range(N_UE):
            if i in visited_UEs:
                continue  # skip UEs already chosen at this time step

            bits_per_symbol = BITS_PER_SYMBOL_by_CQI_value[current_CQI[i]]

            if bits_per_symbol == 0:
                continue  # skip UEs with CQI of 0 since they cannot transmit any bits

            if PF_internal_queue_length_in_bits[i] < bits_per_symbol:
                continue  # skip UEs that do not have enough bits to send at least one symbol

            # PF metric uses current CQI/rate divided by average throughput
            # do not use queue length here because the PF decision should be based on rate, not how many bits are queued
            pf_metric = current_CQI[i] / PF_R_i[i]

            # choose the UE with the highest PF metric
            # ties go to the smaller UE index because we only update on >
            if pf_metric > best_pf_metric:
                best_pf_metric = pf_metric
                best_pf_UE = i

        if best_pf_UE == -1:
            return -1  # no UE had any bits to send, so we cannot assign this RB to anyone

        bits_per_symbol = BITS_PER_SYMBOL_by_CQI_value[current_CQI[best_pf_UE]]

        # give this UE as many RBs as possible
        while tot_assigned_RBs < N_RB:
            if PF_internal_queue_length_in_bits[best_pf_UE] < bits_per_symbol:
                break  # this UE does not have enough bits to send another symbol

            nsymbols = PF_internal_queue_length_in_bits[best_pf_UE] // bits_per_symbol
            nsymbols_sent = min(nsymbols, 84)  # limit to 84 symbols per RB
            nbits_sent = nsymbols_sent * bits_per_symbol  # convert symbols to bits

            if nbits_sent == 0:
                break  # this UE cannot send any bits

            UE_to_RB_nbits[best_pf_UE] += nbits_sent  # update bits sent to this UE
            UE_to_RB_count[best_pf_UE] += 1  # update RB count for this UE
            r_i[best_pf_UE] += nbits_sent  # update bits sent during this time step

            PF_internal_queue_length_in_bits[best_pf_UE] -= nbits_sent  # update internal queue
            tot_assigned_RBs += 1

        visited_UEs.add(best_pf_UE)  # mark this UE as already chosen for this time step

    # update average throughput for each UE after this time step
    for i in range(N_UE):
        PF_R_i[i] = BETA * PF_R_i[i] + (1 - BETA) * r_i[i]

    return 0


if __name__ == '__main__':
    # start main function
    main()
